using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Extensions.Options;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Contracts;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.Common.Serialization;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.Common.Window;

namespace Parchwell.Verifier.Judge;

/// <summary>Reads only bounded receipts and verifier results to build one phase candidate.</summary>
internal sealed class JudgeHandler(IOptions<VerifierHostOptions> configured, IVerifierArtifactStore verifier,
    IProducerArtifactStore producer, TimeProvider clock, VerifierCompletionState? completion=null) : IVerifierModeHandler
{
    // These are the fixed judge-side parser bounds. The chart supplies
    // ScenarioLoadOptions to verifier Jobs, but judge parsing uses this fixed profile.
    private static readonly InputLimits JudgeLimits = new(32, 16_777_216, 83_886_080,
        1_048_576, 100_000, 1_000_000, 65_536);

    public VerifierMode Mode => VerifierMode.Judge;

    public async Task<int> ExecuteAsync(CancellationToken cancellationToken)
    {
        VerifierHostOptions options=configured.Value;
        if (options.ScenarioId == "B10" && VerifierHostOptions.IsB10ScientificRunId(options.RunId))
            return await B10FinalJudge.ExecuteAsync(options, verifier, producer, clock, completion, cancellationToken).ConfigureAwait(false);
        bool b10=options.ScenarioId=="B10";
        DateTimeOffset judgeStarted=clock.GetUtcNow();
        DateTimeOffset? phaseStarted=null;
        string prefix=PhaseIdentity.PhasePrefix(options.RunId!,options.Phase!);
        BlobListing listing;
        try { listing=await Bounded(ct=>verifier.ListAsync(prefix,ct),options,clock,cancellationToken).ConfigureAwait(false); }
        catch(OperationCanceledException) when(!cancellationToken.IsCancellationRequested) { listing=new([],0,false,"judge_io_timeout"); }
        var expected=new HashSet<string>(Enumerable.Range(1,5).Select(i=>$"r{i}"),StringComparer.Ordinal);
        bool extra=listing.Names.Where(n=>n.StartsWith(prefix,StringComparison.Ordinal)).Select(n=>n[prefix.Length..])
            .Where(n=>n.Contains('/',StringComparison.Ordinal)).Select(n=>n.Split('/')[0]).Any(n=>!expected.Contains(n));
        InputLimits limits=JudgeLimits;
        var inputBudget=new InputBudget(limits);
        inputBudget.ConsumeEntries(listing.Names.Count);
        var slots=new List<PhaseRepeatEvidence>(5);
        var originals=new List<B10OriginalEvidence>(5);
        var acceptedVersions=new List<(string? Generator,string? Kafka,string? Native,string? Dotnet)>();
        var acceptedA01=new List<Parchwell.Verifier.Common.Results.A01RecordedEvidence>();
        bool consumerScenario=ConsumerPlanValidation.IsConsumerScenario(options.ScenarioId);
        var consumerBlocks=new ConsumerProjection?[5];
        for(int i=1;i<=5;i++)
        {
            string repeat=PhaseIdentity.RepeatPrefix(options.RunId!,options.Phase!,i);
            bool present=listing.Names.Any(n=>n.StartsWith(repeat,StringComparison.Ordinal));
            bool startAccepted=false,publicationAccepted=false,receiptValid=false,knownInvalid=false,trustedIncomplete=false;
            bool? jobBinding=null,registrationCount=null,inventoryCoverage=null;
            OutcomeCounts? counts=null;DuplicateBreakdown? duplicateBreakdown=null;ProbeRepeatObservation? probe=null;string? identity=null;WorkloadObservation? workload=null;
            BrokerConnectionCount? brokerCount=null; B04RecordedEvidence? b04Evidence=null; BatchingRecordedEvidence? batchingEvidence=null;
            byte[]? startBytes=null,note=null,inventory=null;
            B10IntakeEvidence? b10Intake=null;
            IReadOnlyList<B10ProducerObservation>? b10Observations=null;
            ArtifactReference? originalResult=null,originalReceipt=null;
            bool windowChecksComplete=false; DateTimeOffset? verifyCompleted=null;
            string producersPrefix=PhasePaths.ProducersPrefix(options.RunId!,options.Phase!,i);
            try
            {
                BlobListing producerListing=await Bounded(ct=>producer.ListAsync(producersPrefix,ct),options,clock,cancellationToken).ConfigureAwait(false);
                inputBudget.ConsumeEntries(producerListing.Names.Count);
                string[] registrationNames=producerListing.Names.Where(n=>n.EndsWith("/registration.json",StringComparison.Ordinal)).Order(StringComparer.Ordinal).ToArray();
                registrationCount=producerListing.IsComplete && registrationNames.Length>1 ? false : null;
                ProducerRegistration? registration=null,restartRegistration=null;
                if(b10)
                {
                    var registrations=new List<(string PathInstance,ProducerRegistration Registration)>(2);
                    bool malformed=false;
                    try
                    {
                        foreach(string registrationName in registrationNames.Take(2))
                        {
                            if(!TryGetRegistrationInstance(registrationName,producersPrefix,out string? instance))
                            {
                                malformed=true;
                                continue;
                            }
                            byte[]? registrationContent=await Bounded(ct=>producer.ReadAsync(registrationName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                            if(registrationContent is null)continue;
                            inputBudget.ConsumeBytes(registrationContent.LongLength);
                            try { registrations.Add((instance!,PhaseWireCodec.ReadRegistration(registrationContent))); }
                            catch(Exception ex) when(ex is FormatException or System.Text.Json.JsonException or InvalidOperationException or ArgumentException)
                            { malformed=true; }
                        }
                    }
                    finally
                    {
                        B10RegistrationJudgement observed=B10JudgeChecks.EvaluateRegistrations(options,i,producerListing.IsComplete,
                            registrations,registrationNames.Length,malformed);
                        jobBinding=observed.JobBinding;
                        registrationCount=observed.RegisteredProducerCount;
                        registration=observed.First;
                        restartRegistration=observed.Restart;
                        identity=registration?.Identity.InstanceId;
                    }
                }
                else if(registrationNames.Length==1 && TryGetRegistrationInstance(registrationNames[0],producersPrefix,out string? registeredInstance))
                {
                    byte[]? registrationBytes=await Bounded(ct=>producer.ReadAsync(registrationNames[0],ct),options,clock,cancellationToken).ConfigureAwait(false);
                    if(registrationBytes is not null)
                    {
                        inputBudget.ConsumeBytes(registrationBytes.LongLength);
                        try { registration=PhaseWireCodec.ReadRegistration(registrationBytes); }
                        catch(FormatException) { registrationCount=false; }
                        catch(System.Text.Json.JsonException) { registrationCount=false; }
                        catch(InvalidOperationException) { registrationCount=false; }
                        catch(ArgumentException) { registrationCount=false; }
                        if(registration is not null)
                        {
                            registrationCount=producerListing.IsComplete&&registrationNames.Length==1?true:null;
                            string instance=registeredInstance!;
                            jobBinding=registration.Identity.ScenarioId==options.ScenarioId&&registration.Identity.ConfigurationId==options.ConfigurationId&&
                                registration.Identity.RunId==options.RunId&&registration.Phase==options.Phase&&registration.RepeatNumber==i&&
                                registration.JobName==PhaseIdentity.JobName(options.RunId!,options.Phase!,i)&&registration.Identity.InstanceId==instance&&
                                registration.Identity.ExpectedInstanceId==instance&&registration.SourceCommit==options.SourceCommit;
                            identity=registration.Identity.InstanceId;
                        }
                    }
                }
                else if(registrationNames.Length==1)
                {
                    // A suffix match alone is not a registration path. Reject
                    // malformed coordinates before slicing the instance name.
                    registrationCount=false;
                }
                string startName=PhasePaths.StartLineCompletion(options.RunId!,options.Phase!,i);
                startBytes=await Bounded(ct=>verifier.ReadAsync(startName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                if(startBytes is not null)
                {
                    inputBudget.ConsumeBytes(startBytes.LongLength);
                    WorkerReceipt r;
                    try { r=PhaseWireCodec.ReadReceipt(startBytes); }
                    catch(PhaseWireIdentityException)
                    {
                        // The codec rejects a known identity/Job binding before
                        // the ordinary receipt checks below can run. Preserve J4
                        // as a failure; the outer malformed-evidence path may
                        // still mark the remaining evidence incomplete.
                        jobBinding=false;
                        throw;
                    }
                    catch(FormatException ex) when(ex.InnerException is ArgumentException)
                    {
                        // An unsupported phase or out-of-range repeat on the
                        // start-line receipt is a known slot-binding failure.
                        // Keep J4 false while the slot follows the usual
                        // malformed-evidence path for its other checks.
                        jobBinding=false;
                        throw;
                    }
                    // J4 is a binding check, not a consequence of accepting the
                    // whole start-line publication under J2. Preserve a known
                    // slot/source/Job mismatch even when the receipt's other
                    // artifacts or the verify publication are unavailable.
                    RunIdentity? startIdentity=r.Identity;
                    bool startBinding=r.ScenarioId==options.ScenarioId&&r.ConfigurationId==options.ConfigurationId&&
                        r.RunId==options.RunId&&r.Phase==options.Phase&&r.Repeat==i&&
                        r.SourceCommit==options.SourceCommit&&
                        r.JobName==PhaseIdentity.StartLineJobName(options.RunId!,options.Phase!,i)&&
                        startIdentity is not null&&startIdentity.ScenarioId==options.ScenarioId&&startIdentity.ConfigurationId==options.ConfigurationId&&
                        startIdentity.RunId==options.RunId&&
                        startIdentity.InstanceId==PhaseIdentity.JobName(options.RunId!,options.Phase!,i)&&
                        startIdentity.ExpectedInstanceId==startIdentity.InstanceId;
                    if(!startBinding)jobBinding=false;
                    string noteName=PhasePaths.StartLine(options.RunId!,options.Phase!,i);
                    string inventoryName=PhasePaths.BrokerInventory(options.RunId!,options.Phase!,i);
                    note=await Bounded(ct=>verifier.ReadAsync(noteName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                    inventory=await Bounded(ct=>verifier.ReadAsync(inventoryName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                    if(note is not null)inputBudget.ConsumeBytes(note.LongLength);
                    if(inventory is not null)inputBudget.ConsumeBytes(inventory.LongLength);
                    bool startContentsValid=false;
                    if(note is not null&&inventory is not null&&r.Identity is not null)
                    {
                        var parsedNote=StartLineNoteCodec.Read(note,noteName,limits,100_000);
                        var parsedInventory=BrokerInventoryReader.Read(inventory,inventoryName,r.Identity,options.SourceCommit!,limits);
                        startContentsValid=parsedNote.IsSuccess&&parsedInventory.IsSuccess&&parsedNote.Value!.Identity==r.Identity&&
                            parsedNote.Value.VerifierCommit==options.SourceCommit && (!b10 ||
                            parsedNote.Value.ExpectedJobNames is { } names && names.SequenceEqual(new[] {
                                PhaseIdentity.JobName(options.RunId!,options.Phase!,i),
                                PhaseIdentity.RestartJobName(options.RunId!,options.Phase!,i)
                            },StringComparer.Ordinal));
                    }
                    startAccepted=r.Mode=="start-line"&&r.ScenarioId==options.ScenarioId&&r.ConfigurationId==options.ConfigurationId&&
                        r.Identity?.ScenarioId==options.ScenarioId&&r.Identity?.ConfigurationId==options.ConfigurationId&&
                        r.RunId==options.RunId&&r.Phase==options.Phase&&r.Repeat==i&&r.SourceCommit==options.SourceCommit&&r.HandlerExitCode==0&&startContentsValid&&
                        r.Artifacts[0].Name==noteName&&r.Artifacts[1].Name==inventoryName&&Matches(r.Artifacts[0],"verifier",noteName,note)&&
                        Matches(r.Artifacts[1],"verifier",inventoryName,inventory);
                    if(startAccepted && DateTimeOffset.TryParse(r.StartedUtc,System.Globalization.CultureInfo.InvariantCulture,System.Globalization.DateTimeStyles.RoundtripKind,out var repeatStarted))
                        phaseStarted=phaseStarted is null||repeatStarted<phaseStarted?repeatStarted:phaseStarted;
                }
                string completionName=PhasePaths.VerifyCompletion(options.RunId!,options.Phase!,i);
                byte[]? completionBytes=await Bounded(ct=>verifier.ReadAsync(completionName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                if(completionBytes is not null)
                {
                    inputBudget.ConsumeBytes(completionBytes.LongLength);
                    originalReceipt=Reference(completionName,completionBytes);
                    WorkerReceipt r=PhaseWireCodec.ReadReceipt(completionBytes);
                    string resultName=PhasePaths.Result(options.RunId!,options.Phase!,i);
                    ArtifactReference resultRef=r.Artifacts.SingleOrDefault()??throw new FormatException("Verify receipt must name one result.");
                    byte[]? resultBytes=await Bounded(ct=>verifier.ReadAsync(resultName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                    if(resultBytes is not null) { inputBudget.ConsumeBytes(resultBytes.LongLength);originalResult=Reference(resultName,resultBytes); }
                    ProducerCompletionReceipt? producerReceipt=null;
                    byte[]? producerReceiptBytes=null;
                    if(!b10&&registration is not null)
                    {
                        string producerReceiptName=PhasePaths.ProducerCompletion(options.RunId!,options.Phase!,i,registration.Identity.InstanceId);
                        producerReceiptBytes=await Bounded(ct=>producer.ReadAsync(producerReceiptName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                        if(producerReceiptBytes is not null)inputBudget.ConsumeBytes(producerReceiptBytes.LongLength);
                        if(producerReceiptBytes is not null)producerReceipt=PhaseWireCodec.ReadProducerCompletion(producerReceiptBytes);
                    }
                    var b10Completions=new List<(ProducerCompletionReceipt? Receipt,byte[]? Bytes)>(2);
                    if(b10)
                    {
                        foreach(ProducerRegistration? role in new[]{registration,restartRegistration})
                        {
                            byte[]? completionContent=null;
                            ProducerCompletionReceipt? parsedCompletion=null;
                            if(role is not null)
                            {
                                string completionObjectName=PhasePaths.ProducerCompletion(options.RunId!,options.Phase!,i,role.Identity.InstanceId);
                                completionContent=await Bounded(ct=>producer.ReadAsync(completionObjectName,ct),options,clock,cancellationToken).ConfigureAwait(false);
                                if(completionContent is not null)
                                {
                                    inputBudget.ConsumeBytes(completionContent.LongLength);
                                    try { parsedCompletion=PhaseWireCodec.ReadProducerCompletion(completionContent,options.Phase!,i,role); }
                                    catch(Exception ex) when(ex is FormatException or System.Text.Json.JsonException or InvalidOperationException or ArgumentException) { }
                                }
                            }
                            b10Completions.Add((parsedCompletion,completionContent));
                        }
                    }
                    receiptValid=r.Mode=="verify"&&r.ScenarioId==options.ScenarioId&&r.ConfigurationId==options.ConfigurationId&&
                        r.Identity?.ScenarioId==options.ScenarioId&&r.Identity?.ConfigurationId==options.ConfigurationId&&
                        r.RunId==options.RunId&&r.Phase==options.Phase&&r.Repeat==i&&r.SourceCommit==options.SourceCommit&&
                        r.HandlerExitCode is 0 or 1&&r.JobName==PhaseIdentity.VerifyJobName(options.RunId!,options.Phase!,i)&&
                        resultRef.Container=="verifier"&&resultRef.Name==resultName&&resultBytes is not null&&resultRef.Length==resultBytes.LongLength&&
                        resultRef.Sha256==Convert.ToHexStringLower(SHA256.HashData(resultBytes));
                    PublicationAcceptanceSnapshot? snapshot=r.PublicationAcceptance;
                    bool snapshotReferencesMatch=snapshot is not null &&
                        Matches(snapshot.StartLine,"verifier",PhasePaths.StartLine(options.RunId!,options.Phase!,i),note) &&
                        Matches(snapshot.BrokerInventory,"verifier",PhasePaths.BrokerInventory(options.RunId!,options.Phase!,i),inventory);
                    bool producerCompletionValid=registration is not null&&producerReceipt is not null&&snapshot is not null&&
                        producerReceipt.Identity==registration.Identity&&producerReceipt.JobName==registration.JobName&&producerReceipt.PodName==registration.PodName&&
                        producerReceipt.PodUid==registration.PodUid&&producerReceipt.SourceCommit==registration.SourceCommit&&
                        Matches(snapshot.ProducerReceipt,"ledger",PhasePaths.ProducerCompletion(options.RunId!,options.Phase!,i,registration.Identity.InstanceId),producerReceiptBytes);
                    publicationAccepted=receiptValid&&snapshotReferencesMatch&&snapshot is not null&&r.RepeatChecks is not null&&startAccepted&&producerCompletionValid&&
                        snapshot.ProducerIdentity==registration?.Identity;
                    if(receiptValid&&resultBytes is not null)
                    {
                        var parsed=VerifierResultCodec.Read(resultBytes,resultName,limits,options.MaxDiagnosticsPerCheck!.Value);
                        if(parsed.IsSuccess&&parsed.Value is VerifierResult result)
                        {
                            ConsumerProjection? consumerBlock=null;
                            bool consumerEvidenceValid=!consumerScenario ? result.Consumer is null : result.Consumer is JsonElement rawBlock &&
                                (consumerBlock=ConsumerEvidenceRules.ReadBlock(rawBlock,ConsumerEvidenceRules.GroupId(options.RunId!,options.Phase!,i),options.ScenarioId,options.ConfigurationId)) is not null;
                            bool fullyComplete=result.Status==VerifierResultStatus.CompleteValid&&(!consumerScenario||consumerBlock?.Status=="complete_valid");
                            bool semanticReceipt = result.VerifierCommit==r.SourceCommit && consumerEvidenceValid &&
                                (r.HandlerExitCode==0 ? fullyComplete : !fullyComplete);
                            receiptValid &= semanticReceipt;
                            bool same=result.Identity.ScenarioId==options.ScenarioId&&result.Identity.ConfigurationId==options.ConfigurationId&&
                                registration is not null&&result.Identity==registration.Identity&&r.Identity==result.Identity;
                            receiptValid&=same;
                            if(receiptValid)consumerBlocks[i-1]=consumerBlock;
                            if(b10)
                            {
                                receiptValid &= registration is not null && restartRegistration is not null &&
                                    r.B10Intake is not null && result.B10Intake is not null &&
                                    B10JudgeChecks.BindsIntake(r.B10Intake,registration,restartRegistration) &&
                                    B10JudgeChecks.BindsIntake(result.B10Intake,registration,restartRegistration) &&
                                    B10JudgeChecks.SameIntake(r.B10Intake,result.B10Intake);
                                bool Accepted(int ordinal,ProducerRegistration? role)
                                {
                                    if(role is null || r.B10Intake is null || r.B10Intake.Producers.Count!=2)return false;
                                    B10ProducerEvidence entry=r.B10Intake.Producers[ordinal];
                                    PublicationAcceptanceSnapshot? accepted=entry.PublicationAcceptance;
                                    return accepted is not null && entry.Identity==role.Identity && entry.JobName==role.JobName &&
                                        entry.PredecessorInstanceId==role.PredecessorInstanceId && b10Completions[ordinal].Receipt is not null &&
                                        Matches(accepted.StartLine,"verifier",PhasePaths.StartLine(options.RunId!,options.Phase!,i),note) &&
                                        Matches(accepted.BrokerInventory,"verifier",PhasePaths.BrokerInventory(options.RunId!,options.Phase!,i),inventory) &&
                                        Matches(accepted.ProducerReceipt,"ledger",PhasePaths.ProducerCompletion(options.RunId!,options.Phase!,i,role.Identity.InstanceId),b10Completions[ordinal].Bytes);
                                }
                                publicationAccepted=receiptValid&&startAccepted&&r.RepeatChecks is not null&&
                                    Accepted(0,registration)&&Accepted(1,restartRegistration);
                            }
                            publicationAccepted&=receiptValid;
                            // J3 binds the result to the verifier receipt and registered producer.
                            // Once that binding fails, its status and check projections are untrusted.
                            if(receiptValid)
                            {
                                if(b10)
                                {
                                    b10Intake=result.B10Intake;
                                    b10Observations=result.B10ProducerObservations;
                                    windowChecksComplete=result.B10WindowChecksComplete==true;
                                    if(DateTimeOffset.TryParse(r.CompletedUtc,System.Globalization.CultureInfo.InvariantCulture,System.Globalization.DateTimeStyles.RoundtripKind,out DateTimeOffset completed))verifyCompleted=completed;
                                }
                                jobBinding=Combine(jobBinding,r.RepeatChecks?.ProducerJobBinding);
                                registrationCount=Combine(registrationCount,r.RepeatChecks?.RegisteredProducerCount);
                                inventoryCoverage=r.RepeatChecks?.BrokerInventoryCoverage switch{"pass"=>true,"fail"=>false,_=>null};
                                if(result.Status==VerifierResultStatus.Invalid)knownInvalid=true;
                                if(result.Status==VerifierResultStatus.Incomplete)trustedIncomplete=true;
                                if(result.Status==VerifierResultStatus.CompleteValid){counts=result.Counts;duplicateBreakdown=result.DuplicateBreakdown;}
                                identity=result.Identity.InstanceId;
                            }
                            // Probe evidence has an independent authorization path: a
                            // message-only invalid result can still carry a usable,
                            // accepted throttle observation. Counts remain status-gated.
                            if(!b10&&receiptValid&&publicationAccepted)probe=result.ProbeObservation;
                            if(!b10&&receiptValid&&publicationAccepted)
                            {
                                workload=result.WorkloadObservation;
                                brokerCount=result.BrokerCount;
                                b04Evidence=result.B04RecordedEvidence;
                                batchingEvidence=result.BatchingRecordedEvidence;
                                if(result.A01RecordedEvidence is not null)acceptedA01.Add(result.A01RecordedEvidence);
                                string? producerKafkaVersion=null,producerNativeVersion=null,producerDotnetVersion=null;
                                result.RuntimeVersions?.TryGetValue("confluent_kafka",out producerKafkaVersion);
                                result.RuntimeVersions?.TryGetValue("librdkafka",out producerNativeVersion);
                                result.RuntimeVersions?.TryGetValue("dotnet",out producerDotnetVersion);
                                acceptedVersions.Add((result.GeneratorVersion,producerKafkaVersion,producerNativeVersion,producerDotnetVersion));
                            }
                            bool inventoryFailed=result.FailedChecks.Contains(24);
                            if(receiptValid && ((inventoryCoverage==true&&inventoryFailed)||(inventoryCoverage==false&&!inventoryFailed)))
                            {
                                knownInvalid=true;
                                inventoryCoverage=false;
                            }
                        }
                        else { receiptValid=false; publicationAccepted=false; trustedIncomplete=true; }
                    }
                    else trustedIncomplete=true;
                }
                if(!producerListing.IsComplete) { trustedIncomplete=true;windowChecksComplete=false; }
            }
            // Exhausting the aggregate phase input budget is an execution failure.
            // It must stop the judge rather than publish a candidate that looks like
            // ordinary unavailable evidence for one slot.
            catch(Exception ex) when(ex is FormatException or System.Text.Json.JsonException or InvalidOperationException or OverflowException or TimeoutException || ex is OperationCanceledException&&!cancellationToken.IsCancellationRequested)
            {
                trustedIncomplete=true;windowChecksComplete=false;
            }
            if(b10 && startAccepted && publicationAccepted && receiptValid && jobBinding==true && registrationCount==true && inventoryCoverage==true && b10Observations is not null)
                foreach(B10ProducerObservation observation in b10Observations)
                {
                    string? kafka=null,native=null,dotnet=null;
                    observation.RuntimeVersions?.TryGetValue("confluent_kafka",out kafka);
                    observation.RuntimeVersions?.TryGetValue("librdkafka",out native);
                    observation.RuntimeVersions?.TryGetValue("dotnet",out dotnet);
                    acceptedVersions.Add((observation.GeneratorVersion,kafka,native,dotnet));
                }
            originals.Add(new(i,originalResult,originalReceipt,windowChecksComplete && receiptValid && publicationAccepted && !knownInvalid && jobBinding==true && registrationCount==true && inventoryCoverage==true,verifyCompleted));
            slots.Add(new(i,present&&!extra,startAccepted,publicationAccepted,receiptValid,jobBinding,registrationCount,inventoryCoverage,knownInvalid,trustedIncomplete,counts,probe,identity,workload,brokerCount,b04Evidence,batchingEvidence,b10Intake,B10ProducerObservations:b10Observations,DuplicateBreakdown:duplicateBreakdown));
        }
        if(!listing.IsComplete)slots=slots.Select(x=>x with{SlotPresent=false,TrustedIncomplete=true}).ToList();
        B10SweepProjection? sweepProjection=null;
        if(b10)
        {
            ArtifactReference? finalizationReference=null,receiptReference=null,noteReference=null;
            B10Finalization? finalization=null; bool accepted=false;
            try
            {
                string finalizationName=PhasePaths.B10Finalization(options.RunId!,options.Phase!);
                string receiptName=PhasePaths.B10SweepCompletion(options.RunId!,options.Phase!);
                string noteName=PhasePaths.SweepLine(options.RunId!,options.Phase!);
                async Task<byte[]?> Read(string name)
                {
                    byte[]? content=await Bounded(ct=>verifier.ReadAsync(name,ct),options,clock,cancellationToken).ConfigureAwait(false);
                    if(content is not null)inputBudget.ConsumeBytes(content.LongLength);
                    return content;
                }
                byte[]? finalizationBytes=await Read(finalizationName).ConfigureAwait(false);
                byte[]? receiptBytes=await Read(receiptName).ConfigureAwait(false);
                byte[]? noteBytes=await Read(noteName).ConfigureAwait(false);
                if(finalizationBytes is not null)finalizationReference=Reference(finalizationName,finalizationBytes);
                if(receiptBytes is not null)receiptReference=Reference(receiptName,receiptBytes);
                if(noteBytes is not null)noteReference=Reference(noteName,noteBytes);
                if(finalizationBytes is not null && receiptBytes is not null)
                {
                    finalization=B10SweepEvidenceCodec.ReadFinalization(finalizationBytes,limits);
                    WorkerReceipt sweepReceipt=PhaseWireCodec.ReadReceipt(receiptBytes);
                    B10SweepLine? sweepLine=noteBytes is null?null:B10SweepEvidenceCodec.ReadSweepLine(noteBytes,limits,100_000);
                    accepted=B10SweepChecks.Accept(options,finalization,sweepReceipt,finalizationReference!,sweepLine,noteReference,originals);
                }
            }
            catch(Exception ex) when(ex is FormatException or System.Text.Json.JsonException or InvalidOperationException or ArgumentException or OverflowException or TimeoutException || ex is OperationCanceledException&&!cancellationToken.IsCancellationRequested)
            { accepted=false; }
            sweepProjection=new(accepted,finalizationReference,receiptReference,noteReference,B10SweepEvidence.ResidualRisk);
            slots=slots.Select((slot,index)=>slot with
            {
                B10Finality=accepted ? new(false,finalization!.Repeats[index]) : new(true),
                TrustedIncomplete=slot.TrustedIncomplete && !(accepted && originals[index].Eligible && listing.IsComplete && finalization!.Repeats[index].ClassificationFinal)
            }).ToList();
        }
        PhaseJudgement judgement=PhaseJudge.Evaluate(options.Phase!,slots,options.ScenarioId);
        // A projection is published only for a slot that passed J2 to J6, the gate the producer
        // side applies to its recorded evidence. The root status combines both judgements.
        ConsumerProjection?[]? consumerRepeats=consumerScenario
            ? judgement.Repeats.Select((r,index)=>r.Checks is {J2:true,J3:true,J4:true,J5:true,J6:true}?consumerBlocks[index]:null).ToArray() : null;
        ConsumerPhaseResult? consumerResult=consumerRepeats is null?null:ConsumerPhaseJudge.Evaluate(judgement,consumerRepeats);
        string rootStatus=consumerResult?.RootStatus??judgement.Status;
        string? CommonVersion(Func<(string? Generator,string? Kafka,string? Native,string? Dotnet),string?> select)
        {
            if(acceptedVersions.Count==0 || b10 && acceptedVersions.Count!=5*2)return null;
            string? first=select(acceptedVersions[0]);
            if(b10 && string.IsNullOrEmpty(first))return null;
            return first is not null&&acceptedVersions.All(v=>StringComparer.Ordinal.Equals(first,select(v)))?first:null;
        }
        long? Sum(Func<Parchwell.Verifier.Common.Results.A01WindowEvidence,long?> select)
        {
            try { long total=0;bool seen=false;foreach(var window in acceptedA01.SelectMany(e=>e.Windows??Array.Empty<Parchwell.Verifier.Common.Results.A01WindowEvidence>())){long? value=select(window);if(value is long v){seen=true;total=checked(total+v);}}return seen?total:null; }
            catch(OverflowException){return null;}
        }
        Parchwell.Verifier.Common.Results.A01WindowEvidence[] a01Windows=acceptedA01.SelectMany(e=>e.Windows??Array.Empty<Parchwell.Verifier.Common.Results.A01WindowEvidence>()).ToArray();
        string[] versionReasons=new Func<(string? Generator,string? Kafka,string? Native,string? Dotnet),string?>[]{v=>v.Generator,v=>v.Kafka,v=>v.Native,v=>v.Dotnet}.Any(selector=>CommonVersion(selector) is null)?["version_unavailable"]:[];
        string[] timingReasons=phaseStarted is null?["timing_unavailable"]:[];
        var candidate=new PhaseCandidate(1,true,options.ScenarioId!,options.ConfigurationId!,options.RunId!,options.Phase!,options.SourceCommit!,rootStatus,judgement.Gate,
            new Dictionary<string,string?>(StringComparer.Ordinal){["verifier"]=typeof(JudgeHandler).Assembly.GetName().Version?.ToString(),["workload_generator"]=CommonVersion(v=>v.Generator),["confluent_kafka"]=CommonVersion(v=>v.Kafka),["librdkafka"]=CommonVersion(v=>v.Native),["dotnet"]=CommonVersion(v=>v.Dotnet)},
            new Dictionary<string,string?>(StringComparer.Ordinal){["loadgen"]=Digest(options.LoadGenImage),["verifier"]=Digest(options.VerifierImage)},
            new Dictionary<string,object?>(StringComparer.Ordinal){["worker_started_utc"]=phaseStarted?.ToString("O",System.Globalization.CultureInfo.InvariantCulture),["judge_completed_utc"]=phaseStarted is null?null:clock.GetUtcNow().ToString("O",System.Globalization.CultureInfo.InvariantCulture),["duration_seconds"]=phaseStarted is null?null:(decimal?)(clock.GetUtcNow()-phaseStarted.Value).TotalSeconds},
            new Dictionary<string,object?>(StringComparer.Ordinal){["error_codes"]=acceptedA01.SelectMany(e=>e.DeliveryErrorCodes??Array.Empty<int>()).Select(x=>x.ToString(System.Globalization.CultureInfo.InvariantCulture)).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Concat(listing.IsComplete?Array.Empty<string>():new[]{listing.FailureCode??"listing_incomplete"}).ToArray(),["max_throttle_ms"]=a01Windows.Where(w=>w.ThrottleMaximumMilliseconds.HasValue).Select(w=>(long?)w.ThrottleMaximumMilliseconds!.Value).Max(),["request_timeout_increment"]=Sum(w=>w.RequestTimeoutsIncrement),["disconnect_increment"]=Sum(w=>w.DisconnectsIncrement),["rtt_p99_ms"]=a01Windows.Where(w=>w.RoundTripP99Microseconds.HasValue).Select(w=>(decimal?)w.RoundTripP99Microseconds!.Value/1000m).Max()},
            judgement.Repeats,judgement.Counts,(consumerResult?.RootReasons??judgement.Reasons).Concat(versionReasons).Concat(timingReasons).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).Take(100).ToArray(),sweepProjection,
            Consumer:consumerResult,ConsumerRepeats:consumerRepeats,DuplicateBreakdown:judgement.DuplicateBreakdown);
        byte[] bytes=PhaseCandidateCodec.Write(candidate);
        string name=PhasePaths.Candidate(options.RunId!,options.Phase!);
        if(options.CandidateOutputName!=name)throw new InvalidOperationException("Candidate path is not the derived phase path.");
        await Bounded(ct=>verifier.CreateAsync(name,bytes,ct),options,clock,cancellationToken).ConfigureAwait(false);
        int exit=rootStatus=="complete_valid"?0:1;
        var candidateReference=new ArtifactReference("verifier",name,bytes.LongLength,Convert.ToHexStringLower(SHA256.HashData(bytes)));
        var receipt=new WorkerReceipt(1,"judge",options.ScenarioId!,options.ConfigurationId!,options.RunId!,options.Phase!,null,
            PhaseIdentity.JudgeJobName(options.RunId!,options.Phase!),options.PodName!,null,options.SourceCommit!,exit,true,
            judgeStarted.ToString("O",System.Globalization.CultureInfo.InvariantCulture),clock.GetUtcNow().ToString("O",System.Globalization.CultureInfo.InvariantCulture),[candidateReference],null,null);
        completion?.SetPendingBlobReceipt(options.VerifierContainer!,PhasePaths.JudgeCompletion(options.RunId!,options.Phase!),PhaseWireCodec.WriteReceipt(receipt));
        return exit;
    }

    private static string? Digest(string? image)
    {
        if(image is null)return null;
        int at=image.LastIndexOf('@');
        return at<0?null:image[(at+1)..];
    }

    private static bool TryGetRegistrationInstance(string name,string producersPrefix,out string? instance)
    {
        instance=null;
        if(!name.StartsWith(producersPrefix,StringComparison.Ordinal))return false;
        string relative=name[producersPrefix.Length..];
        const string suffix="/registration.json";
        if(!relative.EndsWith(suffix,StringComparison.Ordinal))return false;
        string candidate=relative[..^suffix.Length];
        if(candidate.Length is 0 or >128||candidate.Contains('/',StringComparison.Ordinal)||
            candidate.Any(c=>!(char.IsAsciiLetterOrDigit(c)||c is '-' or '_')))return false;
        instance=candidate;
        return true;
    }

    private static ArtifactReference Reference(string name,byte[] bytes)=>new("verifier",name,bytes.LongLength,Convert.ToHexStringLower(SHA256.HashData(bytes)));

    private static bool Matches(ArtifactReference reference,string container,string name,byte[]? bytes)=>
        bytes is not null&&reference.Container==container&&reference.Name==name&&reference.Length==bytes.LongLength&&
        reference.Sha256==Convert.ToHexStringLower(SHA256.HashData(bytes));

    private static bool? Combine(bool? observed,string? receipt) => observed switch
    {
        false => false,
        null => null,
        true => receipt switch { "pass" => true, "fail" => false, _ => null }
    };

    private static async Task<T> Bounded<T>(Func<CancellationToken,Task<T>> operation,VerifierHostOptions options,TimeProvider clock,CancellationToken cancellationToken)
    {
        long origin=clock.GetTimestamp();
        using var deadline=new CancellationTokenSource(options.IoTimeout!.Value,clock);
        using var linked=CancellationTokenSource.CreateLinkedTokenSource(cancellationToken,deadline.Token);
        T result=await operation(linked.Token).ConfigureAwait(false);
        linked.Token.ThrowIfCancellationRequested();
        if(clock.GetElapsedTime(origin)>=options.IoTimeout.Value)throw new TimeoutException("The judge I/O operation budget expired.");
        return result;
    }
    private static async Task Bounded(Func<CancellationToken,Task> operation,VerifierHostOptions options,TimeProvider clock,CancellationToken cancellationToken)
    {
        long origin=clock.GetTimestamp();
        using var deadline=new CancellationTokenSource(options.IoTimeout!.Value,clock);
        using var linked=CancellationTokenSource.CreateLinkedTokenSource(cancellationToken,deadline.Token);
        await operation(linked.Token).ConfigureAwait(false);
        linked.Token.ThrowIfCancellationRequested();
        if(clock.GetElapsedTime(origin)>=options.IoTimeout.Value)throw new TimeoutException("The judge I/O operation budget expired.");
    }
}
