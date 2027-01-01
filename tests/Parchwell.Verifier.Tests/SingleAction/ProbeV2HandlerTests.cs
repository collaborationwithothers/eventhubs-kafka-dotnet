using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Scenario;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.VerifyRun.SingleAction;
using Xunit;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.SingleAction;

public sealed class ProbeV2HandlerTests
{
    private static readonly string[] SuccessEvents = ["candidate","stop","dispose","receipt"];
    private static readonly string[] FailedCleanupEvents = ["candidate","stop","dispose"], CancelledEvents = ["stop", "dispose"];
    [Fact]
    public async Task Given_CompleteEmittedInputs_When_HostRuns_Then_ReceiptFollowsDisposalAndBindsExactCandidateBytes()
    {
        var fixture = await Fixture.CreateAsync();
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Equal(SuccessEvents,fixture.Events);
        byte[] candidateBytes = fixture.Store.Files[fixture.Prefix + "candidate.json"];
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(candidateBytes,16777216);
        Assert.True(SingleActionConfigurationJudgement.V2SmokeAccepted(candidate)); Assert.Null(candidate.ItemAssessment);
        byte[] receiptBytes = fixture.Store.Files[fixture.Prefix + "judge-completion.json"];
        var receipt = ProbeV2Wire.Read<ProbeV2JudgeReceipt>(receiptBytes,65536);
        Assert.Equal(Convert.ToHexStringLower(SHA256.HashData(candidateBytes)),receipt.CandidateSha256);
        Assert.True(SingleActionConfigurationJudgement.V2Published(fixture.Options,"C0",candidate,receipt,candidateBytes));
        Assert.False(SingleActionConfigurationJudgement.V2Published(fixture.Options,"C0",candidate,receipt,candidateBytes.Concat(new byte[] { 32 }).ToArray()));
        string? export = Environment.GetEnvironmentVariable("PARCHWELL_V2_CONTRACT_EXPORT");
        if (!string.IsNullOrEmpty(export))
        {
            Directory.CreateDirectory(export);
            await File.WriteAllBytesAsync(Path.Combine(export,"candidate.json"),candidateBytes,TestContext.Current.CancellationToken);
            await File.WriteAllBytesAsync(Path.Combine(export,"judge-completion.json"),receiptBytes,TestContext.Current.CancellationToken);
        }
    }
    [Fact]
    public async Task Given_CompleteBatchInputs_When_HostRuns_Then_FinalAssessmentRequiresOwnSuccessfulReceipt()
    {
        var fixture = await Fixture.CreateAsync("C1","batch");
        AddBatchPrior(fixture);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Equal(SuccessEvents,fixture.Events);
        byte[] candidateBytes = fixture.Store.Files[fixture.Prefix + "candidate.json"];
        byte[] receiptBytes = fixture.Store.Files[fixture.Prefix + "judge-completion.json"];
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(candidateBytes,16777216);
        var receipt = ProbeV2Wire.Read<ProbeV2JudgeReceipt>(receiptBytes,65536);
        Assert.Equal("confirmed",candidate.ItemAssessment?.Verdict);
        Assert.Contains("full_experiment",candidate.Diagnostics);
        Assert.DoesNotContain("smoke_only",candidate.Diagnostics);
        Assert.True(SingleActionConfigurationJudgement.V2Published(fixture.Options,"C1",candidate,receipt,candidateBytes));
        Assert.False(SingleActionConfigurationJudgement.V2Published(fixture.Options,"C1",candidate,null,candidateBytes));
        Assert.False(SingleActionConfigurationJudgement.V2Published(fixture.Options,"C1",candidate,receipt with { HandlerExitCode = 1 },candidateBytes));
        string? export = Environment.GetEnvironmentVariable("PARCHWELL_V2_BATCH_CONTRACT_EXPORT");
        if (!string.IsNullOrEmpty(export))
        {
            Directory.CreateDirectory(export);
            await File.WriteAllBytesAsync(Path.Combine(export,"candidate.json"),candidateBytes,TestContext.Current.CancellationToken);
            await File.WriteAllBytesAsync(Path.Combine(export,"judge-completion.json"),receiptBytes,TestContext.Current.CancellationToken);
        }
    }
    [Fact]
    public async Task Given_CompletePriorActionError_When_BatchHostJudges_Then_ReceiptBackedErrorSupportsUntestable()
    {
        var fixture = await Fixture.CreateAsync("C1","batch"); AddBatchPrior(fixture,true);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal("complete_valid",candidate.Status);
        Assert.Equal("untestable",candidate.ItemAssessment?.Verdict);
        Assert.Equal("action_error",candidate.ItemAssessment?.Reason);
        Assert.DoesNotContain("v2_controls",candidate.Diagnostics);
        Assert.DoesNotContain("smoke_controls_failed",candidate.Diagnostics);
    }
    [Theory]
    [InlineData("missing")][InlineData("malformed")][InlineData("oversized")]
    public async Task Given_ProposedBatchAssessment_When_LaterInputOverrideOccurs_Then_NoVerdictSurvives(string failure)
    {
        var fixture = await Fixture.CreateAsync("C1","batch"); AddBatchPrior(fixture);
        const string scopePath = "/run/probe-inputs/scope/role-scope.json";
        if (failure == "missing") fixture.Inputs.Files.Remove(scopePath);
        if (failure == "malformed") fixture.Inputs.Files[scopePath] = "{}"u8.ToArray();
        if (failure == "oversized") fixture.Inputs.Files[scopePath] = new byte[131073];
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Null(candidate.ItemAssessment?.Verdict);
        Assert.Equal("incomplete_configuration",candidate.ItemAssessment?.Reason);
        Assert.Null(candidate.Deterministic);
        Assert.All(candidate.Repeats,r => Assert.NotEqual("complete_valid",r.Status));
    }
    private static void AddBatchPrior(Fixture fixture,bool actionError = false)
    {
        var options = ProbeV2Fixture.Options(); options.RunKind = "batch";
        var evidence = ProbeV2Fixture.Evidence(options);
        if (actionError)
        {
            var action = evidence[("C0","action")];
            evidence[("C0","action")] = action with { Capture = action.Capture! with { Repeats = action.Capture.Repeats.Select(row => row with { Result = "error",Delivery = null,Error = new(29,false,"broker","synthetic",10,1) }).ToArray() } };
            var read = evidence[("C0","read")];
            evidence[("C0","read")] = read with { Capture = read.Capture! with { Repeats = read.Capture.Repeats.Select(row => row with
            {
                Admission = "not_applicable_no_delivery",ClientId = null,Terminal = false,ElapsedMs = 0,TerminalUnixMs = null,Settings = new Dictionary<string,string>(StringComparer.Ordinal),OmittedKeys = [],MetadataPartitions = null,Requested = null,Delivery = null,
                ReadObservation = new(0,0,null),Result = null,Error = null,ClientErrors = [],Statistics = [],Diagnostics = []
            }).ToArray() } };
        }
        var candidate = SingleActionConfigurationJudgement.V2Candidate(options,evidence,ProbeV2Fixture.Check(options,evidence),ProbeV2Fixture.Scope(options),new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal));
        byte[] bytes = ProbeV2Wire.Write(candidate,16777216);
        string prefix = ProbeV2Matrix.Prefix(options.RunId,"B08","C0");
        string job = ProbeV2Matrix.Job(options.RunId,"B08","C0","judge");
        var receipt = new ProbeV2JudgeReceipt(2,"single-action-v2-judge",options.RunId,"B08","C0",options.SourceCommit,job,job + "-abc","prior-uid",prefix + "candidate.json",Convert.ToHexStringLower(SHA256.HashData(bytes)),0,true);
        fixture.Store.Files.Add(prefix + "candidate.json",bytes);
        fixture.Store.Files.Add(prefix + "judge-completion.json",ProbeV2Wire.Write(receipt,65536));
    }
    [Theory]
    [InlineData("stop")][InlineData("dispose")]
    public async Task Given_HostCleanupFailure_When_Publishing_Then_NoSuccessfulJudgeReceipt(string failure)
    {
        var fixture = await Fixture.CreateAsync(); fixture.Host.Failure = failure;
        Assert.Equal(1,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Equal(FailedCleanupEvents,fixture.Events); Assert.False(fixture.Store.Files.ContainsKey(fixture.Prefix + "judge-completion.json"));
    }
    [Theory]
    [InlineData("missing","incomplete")][InlineData("invalid","invalid")][InlineData("oversized","incomplete")][InlineData("bad_pod","invalid")]
    public async Task Given_UnusableEvidence_When_JudgeRuns_Then_DiagnosticCandidateAndOwnFinalReceiptRemain(string mutation,string status)
    {
        var fixture = await Fixture.CreateAsync(); string capture = "/run/probe-inputs/run1-b08-c0-action/capture.json";
        if (mutation == "missing") fixture.Inputs.Files.Remove(capture);
        if (mutation == "invalid") fixture.Inputs.Files[capture] = "{}"u8.ToArray();
        if (mutation == "oversized") fixture.Inputs.Files[capture] = new byte[fixture.Options.Limits.MaxCaptureBytes + 1];
        if (mutation == "bad_pod")
        {
            string path = "/run/probe-inputs/run1-b08-c0-action/pod.json";
            var pod = ProbeV2Wire.Read<ProbeV2Pod>(fixture.Inputs.Files[path],65536);
            fixture.Inputs.Files[path] = ProbeV2Wire.Write(pod with { ImageDigest = "sha256:" + new string('c',64) },65536);
        }
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal(status,candidate.Status); Assert.Null(candidate.Deterministic); Assert.Null(candidate.ItemAssessment);
        Assert.False(SingleActionConfigurationJudgement.V2SmokeAccepted(candidate));
        Assert.True(fixture.Store.Files.ContainsKey(fixture.Prefix + "judge-completion.json"));
    }
    [Theory]
    [InlineData("capture",-1)][InlineData("capture",0)][InlineData("capture",1)][InlineData("capture",-2)]
    [InlineData("registration",-1)][InlineData("registration",0)][InlineData("registration",1)][InlineData("registration",-2)]
    [InlineData("pod",-1)][InlineData("pod",0)][InlineData("pod",1)][InlineData("pod",-2)]
    [InlineData("scope",-1)][InlineData("scope",0)][InlineData("scope",1)][InlineData("scope",-2)]
    public async Task Given_MountedInputBytes_When_JudgeRuns_Then_ExactBoundIsInclusiveAndEmptyIsMalformed(string kind,int delta)
    {
        var fixture = await Fixture.CreateAsync();
        string path = kind == "scope" ? "/run/probe-inputs/scope/role-scope.json" : "/run/probe-inputs/run1-b08-c0-action/" + kind + ".json";
        int limit = kind switch { "capture" => fixture.Options.Limits.MaxCaptureBytes,"scope" => 131072,_ => 65536 };
        fixture.Inputs.Files[path] = delta == -2 ? [] : Pad(fixture.Inputs.Files[path],limit + delta);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal(delta == -2 ? "invalid" : delta > 0 ? "incomplete" : "complete_valid",candidate.Status);
        string[] reasons = candidate.Diagnostics.Concat(candidate.Repeats.SelectMany(row => row.Reasons)).ToArray();
        Assert.Equal(delta > 0,reasons.Contains("v2_capture_limit",StringComparer.Ordinal));
        Assert.Equal(delta == -2,reasons.Contains("v2_wire",StringComparer.Ordinal));
    }

    [Theory]
    [InlineData("files",-1)][InlineData("files",0)][InlineData("files",1)]
    [InlineData("bytes",-1)][InlineData("bytes",0)][InlineData("bytes",1)]
    public async Task Given_AggregateInputBudget_When_JudgeRuns_Then_TotalAtLimitIsAdmittedAndExceededIsIncomplete(string kind,int delta)
    {
        var fixture = await Fixture.CreateAsync();
        if (kind == "files") fixture.Options.JudgeLimits.MaxInputFiles = fixture.Inputs.Files.Count + delta;
        else fixture.Options.JudgeLimits.MaxTotalInputBytes = fixture.Inputs.Files.Values.Sum(bytes => bytes.Length) + delta;
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal(delta < 0 ? "incomplete" : "complete_valid",candidate.Status);
        Assert.Equal(delta < 0,candidate.Diagnostics.Contains("v2_capture_limit",StringComparer.Ordinal));
        Assert.DoesNotContain("v2_wire",candidate.Diagnostics);
    }

    [Theory]
    [InlineData("candidate",-1)][InlineData("candidate",0)][InlineData("candidate",1)][InlineData("candidate",-2)]
    [InlineData("receipt",-1)][InlineData("receipt",0)][InlineData("receipt",1)][InlineData("receipt",-2)]
    public async Task Given_PriorBlobBytes_When_FinalJudgeRuns_Then_ExhaustionRetainsItsDiagnostic(string kind,int delta)
    {
        var fixture = await Fixture.CreateAsync("C1");
        string prefix = ProbeV2Matrix.Prefix("run1","B08","C0");
        byte[] bytes = ProbeV2Wire.Write(ProbeV2Fixture.Candidate(),16777216);
        if (kind == "candidate") bytes = delta == -2 ? [] : Pad(bytes,16777216 + delta);
        var receipt = new ProbeV2JudgeReceipt(2,"single-action-v2-judge","run1","B08","C0",ProbeV2Fixture.Source,
            "run1-b08-c0-judge","run1-b08-c0-judge-abc","prior-uid",prefix + "candidate.json",Convert.ToHexStringLower(SHA256.HashData(bytes)),0,true);
        byte[] receiptBytes = ProbeV2Wire.Write(receipt,65536);
        if (kind == "receipt") receiptBytes = delta == -2 ? [] : Pad(receiptBytes,65536 + delta);
        fixture.Store.Files.Add(prefix + "candidate.json",bytes);
        fixture.Store.Files.Add(prefix + "judge-completion.json",receiptBytes);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal(delta is 1 or -2 ? "incomplete" : "complete_valid",candidate.Status);
        Assert.Equal(delta > 0,candidate.Diagnostics.Contains("v2_capture_limit",StringComparer.Ordinal));
        if (delta is 1 or -2) Assert.Contains("v2_controls",candidate.Diagnostics);
    }

    private static ProbeV2Repeat WithBackoff(ProbeV2Repeat row,string? value)
    {
        var settings = row.Settings.ToDictionary(x => x.Key,x => x.Value,StringComparer.Ordinal);
        if (value is null) settings.Remove("reconnect.backoff.ms"); else settings["reconnect.backoff.ms"] = value;
        return row with { Settings = settings };
    }

    [Theory]
    [InlineData("A06","C0","action","2000",true)]
    [InlineData("A06","C1","action","2000",true)]
    [InlineData("A06","C0","action","100",false)]
    [InlineData("A06","C0","action",null,false)]
    [InlineData("A06","C1","action","100",false)]
    [InlineData("A06","C1","action",null,false)]
    [InlineData("A06","C1","read","2000",false)]
    [InlineData("A05","C1","action","2000",false)]
    public async Task Given_ReconnectBackoff_When_Judged_Then_OnlyTheDeclaredValueIsAccepted(string item,string configuration,string stage,string? value,bool accepted)
    {
        var fixture = await Fixture.CreateAsync(configuration,item: item);
        string path = $"/run/probe-inputs/run1-{item.ToLowerInvariant()}-{configuration.ToLowerInvariant()}-{stage}/capture.json";
        var capture = ProbeV2Wire.Read<ProbeV2CaptureFile>(fixture.Inputs.Files[path],2097152);
        fixture.Inputs.Files[path] = ProbeV2Wire.Write(capture with { Repeats = capture.Repeats.Select(row => row.Repeat == 3 ? WithBackoff(row,value) : row).ToArray() },2097152);
        var candidate = await JudgeAsync(fixture);
        Assert.All(candidate.Repeats,repeat => Assert.Equal(!accepted && repeat.Repeat == 3,repeat.Reasons.Contains("v2_configuration",StringComparer.Ordinal)));
        if (!accepted) Assert.Equal("invalid",candidate.Repeats[2].Status);
    }

    private const string A06Action = "/run/probe-inputs/run1-a06-c1-action/";

    private static async Task<Fixture> A06Async(string runKind = "smoke")
    {
        var fixture = await Fixture.CreateAsync("C1",runKind,"A06");
        fixture.Options.Limits.MaxClientErrors = 32;
        var pod = ProbeV2Wire.Read<ProbeV2Pod>(fixture.Inputs.Files[A06Action + "pod.json"],65536);
        var record = new ProbeV2Connection(1,"probe_v2_connection",true,"run1","A06","C1","action",ProbeV2Fixture.Source,pod.JobName,pod.PodName,pod.PodUid,
            pod.ServiceAccount,9093,"resolved",1,[new(1,"ipv4","public","connected",5)]);
        fixture.Inputs.Files[A06Action + "connection.json"] = ProbeV2Wire.Write(record,65536);
        return fixture;
    }
    private static void Change(Fixture fixture,string stage,Func<ProbeV2Repeat,ProbeV2Repeat> change)
    {
        string path = $"/run/probe-inputs/run1-{fixture.Options.ScenarioId.ToLowerInvariant()}-c1-{stage}/capture.json";
        var capture = ProbeV2Wire.Read<ProbeV2CaptureFile>(fixture.Inputs.Files[path],2097152);
        fixture.Inputs.Files[path] = ProbeV2Wire.Write(capture with { Repeats = capture.Repeats.Select(change).ToArray() },2097152);
    }
    private static async Task<ProbeV2Candidate> JudgeAsync(Fixture fixture)
    {
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        return ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
    }

    [Fact]
    public async Task Given_CountedErrors_When_Judged_Then_TheRepeatIsComplete()
    {
        var fixture = await A06Async();
        // The rows keep librdkafka's ending, and the first total counts thousands more errors than it has rows.
        var rows = ProbeV2ErrorTotalsTests.Long().Rows
            .Select(row => row.Code == 29 ? row with { Reason = "refused. (after 1ms in state AUTH_REQ)" } : row).ToArray();
        ProbeV2ErrorTotal[] totals = [new(29,false,"broker","refused.",5799,440,290340),new(-187,false,"local","1/1 brokers are down",1,440,440)];
        Change(fixture,"action",row =>
        {
            var statistic = ProbeV2Fixture.Statistic(row.ClientId!,row.Action,301,300101) with { Sequence = 50 };
            return row with
            {
                Result = "error",Delivery = null,Error = new(-192,false,"local","timed out",300100,40),ElapsedMs = 300100,TerminalUnixMs = 300100,
                ClientErrors = rows,ClientErrorTotals = totals,Statistics = [statistic]
            };
        });
        Change(fixture,"read",row => row with
        {
            Admission = "not_applicable_no_delivery",ClientId = null,Terminal = false,ElapsedMs = 0,TerminalUnixMs = null,Settings = new Dictionary<string,string>(StringComparer.Ordinal),
            OmittedKeys = [],Requested = null,ReadObservation = new(0,0,null),Result = null,Statistics = []
        });
        var candidate = await JudgeAsync(fixture);
        Assert.All(candidate.Repeats,repeat =>
        {
            Assert.Empty(repeat.Reasons);
            Assert.Equal("complete_valid",repeat.Status);
            Assert.Equal(new SingleActionOutcome("error",-192,false,"local"),repeat.OutcomeClass);
        });
    }

    [Theory]
    [InlineData("A05","action")][InlineData("A06","read")][InlineData("A06","not_attempted")]
    public async Task Given_TotalsOnAnotherRepeat_When_Judged_Then_ItIsInvalid(string item,string stage)
    {
        var fixture = item == "A06" ? await A06Async() : await Fixture.CreateAsync("C1",item: item);
        Change(fixture,stage == "not_attempted" ? "action" : stage,row => row.Repeat != 3 ? row : stage != "not_attempted"
            ? row with { ClientErrorTotals = [] }
            : new ProbeV2Repeat(3,"not_attempted_cleanup",null,row.Action,false,0,null,new Dictionary<string,string>(StringComparer.Ordinal),[],null,null,null,
                new(0,0,null),null,null,[],[],["not_attempted_cleanup"],[]));
        var candidate = await JudgeAsync(fixture);
        Assert.All(candidate.Repeats,repeat => Assert.Equal(repeat.Repeat == 3,repeat.Reasons.Contains("v2_error_totals",StringComparer.Ordinal)));
        Assert.Equal("invalid",candidate.Repeats[2].Status);
    }

    [Theory]
    [InlineData(2,true)][InlineData(1,false)]
    public async Task Given_PublicSendWithDefectiveTotals_When_BatchJudged_Then_TheSecurityFindingStays(int count,bool defective)
    {
        var fixture = await A06Async("batch");
        Change(fixture,"action",row => row.Repeat != 3 ? row : row with
        {
            ClientErrors = [new(29,false,"broker","refused.",5,2)],
            ClientErrorTotals = [new(29,false,"broker","refused.",count,5,5)]
        });
        var candidate = await JudgeAsync(fixture);
        Assert.True(candidate.SecurityFinding);
        Assert.Null(candidate.ItemAssessment?.Verdict);
        Assert.Equal("security_finding_requires_hari",candidate.ItemAssessment?.Reason);
        Assert.Equal(defective,candidate.Repeats[2].Reasons.Contains("v2_error_totals",StringComparer.Ordinal));
        Assert.Equal(defective,candidate.Repeats[2].Status == "invalid");
    }

    private static byte[] Pad(byte[] source,int length)
    {
        byte[] padded = new byte[length]; padded.AsSpan().Fill(32); source.CopyTo(padded,0); return padded;
    }

    [Theory]
    [InlineData("registration")][InlineData("capture")][InlineData("pod")]
    public async Task Given_MissingFileAndWrongAvailableIdentity_When_HostPublishes_Then_CandidateIsInvalid(string missing)
    {
        var fixture = await Fixture.CreateAsync(); string root = "/run/probe-inputs/run1-b08-c0-action/";
        fixture.Inputs.Files.Remove(root + missing + ".json");
        if (missing == "pod")
        {
            var registration = ProbeV2Wire.Read<ProbeV2Registration>(fixture.Inputs.Files[root + "registration.json"],65536);
            fixture.Inputs.Files[root + "registration.json"] = ProbeV2Wire.Write(registration with { SourceCommit = new string('2',40) },65536);
        }
        else
        {
            var pod = ProbeV2Wire.Read<ProbeV2Pod>(fixture.Inputs.Files[root + "pod.json"],65536);
            fixture.Inputs.Files[root + "pod.json"] = ProbeV2Wire.Write(pod with { ImageDigest = "sha256:" + new string('c',64) },65536);
        }
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal("invalid",candidate.Status); Assert.Null(candidate.Deterministic);
        Assert.All(candidate.Repeats,row => { Assert.Contains("v2_identity",row.Reasons); Assert.Contains("v2_completion",row.Reasons); });
    }

    [Fact]
    public async Task Given_ExistingCandidate_When_JudgeRuns_Then_CreateOnlyWriteCannotOverwriteIt()
    {
        var fixture = await Fixture.CreateAsync(); fixture.Store.Files.Add(fixture.Prefix + "candidate.json","existing"u8.ToArray());
        Assert.Equal(1,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Equal("existing",Encoding.UTF8.GetString(fixture.Store.Files[fixture.Prefix + "candidate.json"]));
        Assert.False(fixture.Store.Files.ContainsKey(fixture.Prefix + "judge-completion.json"));
    }
    [Theory]
    [InlineData("valid",true)][InlineData("hash",false)][InlineData("missing_receipt",false)][InlineData("image",false)][InlineData("forged_aggregate",false)]
    public async Task Given_PriorConfiguration_When_FinalJudgeRuns_Then_OnlyBoundPublishedCandidateIsAControl(string mutation,bool valid)
    {
        var fixture = await Fixture.CreateAsync("C1"); var prior = ProbeV2Fixture.Candidate();
        if (mutation == "image") prior.ImageDigests["loadgen"] = "sha256:" + new string('c',64);
        if (mutation == "forged_aggregate") prior = prior with { Repeats = prior.Repeats.Select(row => row with { Status = "incomplete" }).ToArray() };
        string prefix = ProbeV2Matrix.Prefix("run1","B08","C0"); byte[] bytes = ProbeV2Wire.Write(prior,16777216);
        fixture.Store.Files.Add(prefix + "candidate.json",bytes);
        var receipt = new ProbeV2JudgeReceipt(2,"single-action-v2-judge","run1","B08","C0",ProbeV2Fixture.Source,
            "run1-b08-c0-judge","run1-b08-c0-judge-abc","prior-uid",prefix + "candidate.json",
            mutation == "hash" ? new string('0',64) : Convert.ToHexStringLower(SHA256.HashData(bytes)),0,true);
        if (mutation != "missing_receipt") fixture.Store.Files.Add(prefix + "judge-completion.json",ProbeV2Wire.Write(receipt,65536));
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.Equal(valid,SingleActionConfigurationJudgement.V2SmokeAccepted(candidate));
        Assert.Equal(valid ? "complete_valid" : "incomplete",candidate.Status);
    }

    [Fact]
    public async Task Given_ApplicationStopping_When_ReadingInputs_Then_CancellationPreventsPublicationAndStillCleansUp()
    {
        var fixture = await Fixture.CreateAsync(); fixture.Inputs.BeforeRead = fixture.Lifetime.StopApplication;
        Assert.Equal(1,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Empty(fixture.Store.Files); Assert.Equal(CancelledEvents,fixture.Events);
    }

    [Theory]
    [InlineData("capture_rejected:MaxClientErrors:observed=9:allowed=8",true)]
    [InlineData("capture_rejected:MaxErrorBytes:observed=1025:allowed=1024",false)]
    public async Task Given_ErrorLimitDiagnostic_When_JudgeRuns_Then_ReasonNamesTheLimit(string diagnostic,bool named)
    {
        var fixture = await Fixture.CreateAsync(item: "F06",actionDiagnostic: diagnostic);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        foreach (var repeat in candidate.Repeats)
        {
            Assert.Equal(repeat.Repeat == 3,repeat.Reasons.Contains("v2_capture_limit",StringComparer.Ordinal));
            Assert.Equal(repeat.Repeat == 3 && named,repeat.Reasons.Contains("v2_client_error_limit",StringComparer.Ordinal));
        }
        Assert.Equal("incomplete",candidate.Repeats[2].Status);
    }

    [Theory]
    [InlineData("C2",9092,true)][InlineData("C2",9093,false)][InlineData("C0",9092,false)]
    public async Task Given_CapturedPort_When_Judged_Then_OnlyTheDeclaredPortIsFaithful(string configuration,int port,bool faithful)
    {
        var fixture = await Fixture.CreateAsync(configuration,item: "A05",capturedPort: port);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.All(candidate.Repeats,row => Assert.Equal(!faithful,row.Reasons.Contains("v2_configuration",StringComparer.Ordinal)));
    }

    [Theory]
    [InlineData("A05","C0",true)][InlineData("A06","C1",true)][InlineData("B08","C0",false)][InlineData("E01","C0",false)][InlineData("F06","C0",false)]
    public async Task Given_Item_When_Judged_Then_OnlyNetworkItemsReadTheConnectionRecord(string item,string configuration,bool read)
    {
        var fixture = await Fixture.CreateAsync(configuration,item: item);
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        Assert.Equal(read,fixture.Inputs.Reads.Contains($"/run/probe-inputs/run1-{item.ToLowerInvariant()}-{configuration.ToLowerInvariant()}-action/connection.json",StringComparer.Ordinal));
    }

    [Theory]
    [InlineData("valid",null)][InlineData("absent","v2_connection")][InlineData("oversized","v2_connection")]
    public async Task Given_MountedConnectionRecord_When_Judged_Then_ItReachesTheJudgement(string mutation,string? reason)
    {
        var fixture = await Fixture.CreateAsync(item: "A05",capturedPort: 9093);
        const string root = "/run/probe-inputs/run1-a05-c0-action/";
        var pod = ProbeV2Wire.Read<ProbeV2Pod>(fixture.Inputs.Files[root + "pod.json"],65536);
        var record = new ProbeV2Connection(1,"probe_v2_connection",true,"run1","A05","C0","action",ProbeV2Fixture.Source,pod.JobName,pod.PodName,pod.PodUid,
            pod.ServiceAccount,9093,"resolved",1,[new(1,"ipv4","private","connected",5)]);
        byte[] bytes = ProbeV2Wire.Write(record,65536);
        if (mutation != "absent") fixture.Inputs.Files[root + "connection.json"] = mutation == "oversized" ? Pad(bytes,65537) : bytes;
        Assert.Equal(0,await ProbeV2Host.RunAsync(() => fixture.Host));
        var candidate = ProbeV2Wire.Read<ProbeV2Candidate>(fixture.Store.Files[fixture.Prefix + "candidate.json"],16777216);
        Assert.All(candidate.Repeats,row => Assert.Equal(reason is null ? [] : [reason],row.Reasons.Where(x => x.StartsWith("v2_connection",StringComparison.Ordinal))));
    }

    private sealed class Lifetime : IHostApplicationLifetime,IDisposable
    {
        private readonly CancellationTokenSource stopping = new();
        public CancellationToken ApplicationStarted => CancellationToken.None;
        public CancellationToken ApplicationStopping => stopping.Token;
        public CancellationToken ApplicationStopped => CancellationToken.None;
        public void StopApplication() => stopping.Cancel();
        public void Dispose() => stopping.Dispose();
    }

    private sealed class Fixture
    {
        internal Lifetime Lifetime { get; } = new();
        internal ProbeV2Options Options { get; private set; } = null!;
        internal Inputs Inputs { get; } = new();
        internal List<string> Events { get; } = [];
        internal Store Store { get; private set; } = null!;
        internal TestHost Host { get; private set; } = null!;
        internal string Prefix => ProbeV2Matrix.Prefix(Options.RunId,Options.ScenarioId,Options.ConfigurationId);
        internal static async Task<Fixture> CreateAsync(string configuration = "C0",string runKind = "smoke",string item = "B08",string? actionDiagnostic = null,int? capturedPort = null)
        {
            var fixture = new Fixture { Options = ProbeV2Fixture.Options(item,configuration) }; fixture.Store = new(fixture.Events); fixture.Options.RunKind = runKind;
            var loader = new ScenarioLoader(new FileSystemScenarioSource(AppContext.BaseDirectory),Microsoft.Extensions.Options.Options.Create(fixture.Options.ScenarioLoadOptions));
            var loaded = await loader.LoadAsync(item,TestContext.Current.CancellationToken); var resolver = new ProbeV2Resolver(fixture.Options);
            foreach (var (_,evidence) in ProbeV2Fixture.Evidence(fixture.Options))
            {
                var capture = evidence.Capture!; var matrix = ProbeV2Matrix.For(item,evidence.Configuration,evidence.Stage);
                var rows = capture.Repeats.Select(row =>
                {
                    var resolved = resolver.Resolve(loaded,row.ClientId!,evidence.Configuration,matrix.Role);
                    return row with { Settings = resolved.Settings.ToDictionary(x => x.Key,x => x.Value.Value,StringComparer.Ordinal),
                        OmittedKeys = resolved.Omissions.Select(x => x.Key).Concat(resolved.ScenarioOmissions.IsDefault ? [] : resolved.ScenarioOmissions.Select(x => x.Key)).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray() };
                }).ToArray();
                // The A06 action client adds this one setting to the resolved ones.
                if (item == "A06" && evidence.Stage == "action")
                    rows = rows.Select(row => WithBackoff(row,"2000")).ToArray();
                if (capturedPort is int port && evidence.Stage == "action")
                    rows = rows.Select(row =>
                    {
                        var settings = row.Settings.ToDictionary(x => x.Key,x => x.Value,StringComparer.Ordinal);
                        string bootstrap = settings["bootstrap.servers"];
                        settings["bootstrap.servers"] = bootstrap[..bootstrap.LastIndexOf(':')] + ":" + port.ToString(CultureInfo.InvariantCulture);
                        return row with { Settings = settings };
                    }).ToArray();
                if (actionDiagnostic is not null && evidence.Stage == "action") rows[2] = rows[2] with { Diagnostics = ["capture_limit",actionDiagnostic] };
                string root = Path.Combine(fixture.Options.InputRoot,capture.JobName);
                fixture.Inputs.Files.Add(Path.Combine(root,"registration.json"),ProbeV2Wire.Write(evidence.Registration!,65536));
                fixture.Inputs.Files.Add(Path.Combine(root,"capture.json"),ProbeV2Wire.Write(capture with { Repeats = rows },fixture.Options.Limits.MaxCaptureBytes));
                fixture.Inputs.Files.Add(Path.Combine(root,"pod.json"),ProbeV2Wire.Write(evidence.Pod!,65536));
            }
            fixture.Inputs.Files.Add("/run/probe-inputs/scope/role-scope.json",ProbeV2Wire.Write(ProbeV2Fixture.Scope(fixture.Options),131072));
            var handler = new ProbeV2Handler(fixture.Options,fixture.Inputs,fixture.Store,loader,resolver,TimeProvider.System);
            var services = new ServiceCollection().AddSingleton(fixture.Options).AddSingleton<TimeProvider>(TimeProvider.System)
                .AddSingleton<IVerifierArtifactStore>(fixture.Store).AddSingleton<IHostApplicationLifetime>(fixture.Lifetime).AddSingleton(handler).BuildServiceProvider();
            fixture.Host = new(services,fixture.Events); return fixture;
        }
    }
    private sealed class Inputs : IProbeV2Inputs
    {
        internal Dictionary<string,byte[]> Files { get; } = new(StringComparer.Ordinal);
        internal Action? BeforeRead { get; set; }
        internal List<string> Reads { get; } = [];
        public Task<byte[]?> ReadAsync(string path,int maximum,CancellationToken cancellationToken) { Reads.Add(path); BeforeRead?.Invoke(); cancellationToken.ThrowIfCancellationRequested(); return Task.FromResult(Files.GetValueOrDefault(path)); }
    }
    private sealed class Store(List<string> events) : IVerifierArtifactStore
    {
        internal Dictionary<string,byte[]> Files { get; } = new(StringComparer.Ordinal);
        public Task<byte[]?> ReadAsync(string name,CancellationToken cancellationToken) => Task.FromResult(Files.GetValueOrDefault(name));
        public Task<BlobListing> ListAsync(string prefix,CancellationToken cancellationToken) => throw new InvalidOperationException("V2 must not list blobs");
        public Task CreateAsync(string name,byte[] content,CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (!Files.TryAdd(name,content)) throw new IOException("synthetic_duplicate_blob");
            events.Add(name.EndsWith("judge-completion.json",StringComparison.Ordinal) ? "receipt" : "candidate"); return Task.CompletedTask;
        }
    }
    private sealed class TestHost(ServiceProvider provider,List<string> events) : IHost
    {
        internal string? Failure { get; set; }
        public IServiceProvider Services => provider;
        public Task StartAsync(CancellationToken cancellationToken = default) => Task.CompletedTask;
        public Task StopAsync(CancellationToken cancellationToken = default) { events.Add("stop"); if (Failure == "stop") throw new IOException("synthetic"); return Task.CompletedTask; }
        public void Dispose() { events.Add("dispose"); provider.Dispose(); if (Failure == "dispose") throw new IOException("synthetic"); }
    }
}
