using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Scenario;
using Parchwell.Verifier.Common.SingleAction;
using Parchwell.Verifier.Common.Storage;
using Parchwell.Verifier.VerifyRun.SingleAction;
using Xunit;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.SingleAction;

[Collection("VerifierEnvironment")]
public sealed class SingleActionHandlerTests
{
    private static readonly string[] SuccessfulProcessEvents=["candidate","stop","dispose","receipt"], DiagnosticProcessEvents=["candidate","stop","dispose"], CaptureFileReasons=["p3_capture_file"];
    [Theory]
    [InlineData("missing")][InlineData("\"0\"")][InlineData("null")][InlineData("0.5")][InlineData("9223372036854775808")]
    [InlineData("0,\"client_errors_dropped\":0")]
    public async Task Given_MalformedDroppedCount_When_HandlerRuns_Then_FiveP3SlotsAndNoReceipt(string raw)
    {
        var fixture=await HandlerFixture.CreateAsync();
        string json=System.Text.Encoding.UTF8.GetString(fixture.Store.Files[fixture.CaptureName]);const string field="\"client_errors_dropped\":0";
        int index=json.IndexOf(field,StringComparison.Ordinal);Assert.True(index>=0);
        json=json[..index]+(raw=="missing"?"":"\"client_errors_dropped\":"+raw)+json[(index+field.Length+(raw=="missing"?1:0))..];
        fixture.Store.Files[fixture.CaptureName]=System.Text.Encoding.UTF8.GetBytes(json);
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal("invalid",candidate.Status);Assert.Null(candidate.Deterministic);Assert.Null(candidate.OutcomeClass);Assert.Equal(5,candidate.Repeats.Length);
        Assert.All(candidate.Repeats,r=>{Assert.Equal("invalid",r.Status);Assert.Equal(CaptureFileReasons,r.Reasons);Assert.Null(r.OutcomeClass);});
        fixture.Completion.MarkReturned(fixture.Options,1,CancellationToken.None,CancellationToken.None);Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));
    }
    private static SingleActionRepeat WithSample(SingleActionRepeat repeat, int rows, long dropped) => repeat with
    {
        ClientErrors = Enumerable.Repeat(new SingleActionClientError(-1, false, "broker", "synthetic", 1), rows).ToArray(),
        ClientErrorsDropped = dropped
    };

    private static async Task<SingleActionCandidate> JudgeCaptureAsync(HandlerFixture fixture, SingleActionCapture capture, string status)
    {
        byte[] raw = SingleActionWire.Write(capture, 134217728);
        fixture.Store.Files[fixture.CaptureName] = raw.ToArray();
        Assert.Equal(status == "complete_valid" ? 0 : 1, await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        Assert.Equal(raw, fixture.Store.Files[fixture.CaptureName]);
        var candidate = SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix + "candidate.json"]);
        Assert.Equal(status, candidate.Status);
        Assert.Equal(5, candidate.Repeats.Length);
        return candidate;
    }

    [Theory]
    [InlineData("B01", "C0")]
    [InlineData("C08", "C1")]
    public async Task Given_FullErrorSamples_When_HandlerRuns_Then_ExactTerminalOutcomesSurvive(string item, string configuration)
    {
        var fixture = await HandlerFixture.CreateAsync(item: item, configuration: configuration);
        var capture = SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName], 134217728);
        long[] counts = [0, 1, 2, long.MaxValue - 1, long.MaxValue];
        for (int i = 0; i < capture.Repeats.Length; i++)
        {
            var repeat = WithSample(capture.Repeats[i], 64, counts[i]);
            capture.Repeats[i] = item == "B01" ? repeat : repeat with
            {
                Result = SingleActionFixture.Json("\"error\""),
                Error = SingleActionFixture.Json("""{"code":29,"is_fatal":true,"origin":"broker","reason":"synthetic fatal"}""")
            };
        }
        var candidate = await JudgeCaptureAsync(fixture, capture, "complete_valid");
        var expected = item == "B01" ? new SingleActionOutcome("success", null, null, null) : new SingleActionOutcome("error", 29, true, "broker");
        Assert.True(candidate.Deterministic);
        Assert.Equal(expected, candidate.OutcomeClass);
        Assert.All(candidate.Repeats, r =>
        {
            Assert.Equal("complete_valid", r.Status);
            Assert.Empty(r.Reasons);
            Assert.Equal(expected, r.OutcomeClass);
        });
    }

    [Theory]
    [InlineData(0, -1)]
    [InlineData(63, -1)]
    [InlineData(64, -1)]
    [InlineData(0, 1)]
    [InlineData(63, 1)]
    [InlineData(65, 1)]
    public async Task Given_InconsistentSample_When_HandlerRuns_Then_RejectAtOwningBoundary(int rows, long dropped)
    {
        var fixture = await HandlerFixture.CreateAsync();
        var capture = SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName], 134217728);
        capture.Repeats[0] = WithSample(capture.Repeats[0], rows, dropped);
        var candidate = await JudgeCaptureAsync(fixture, capture, "invalid");
        if (rows == 65)
        {
            Assert.All(candidate.Repeats, r => { Assert.Equal("invalid", r.Status); Assert.Equal(CaptureFileReasons, r.Reasons); });
            return;
        }
        AssertInvalidOutcome(candidate);
    }

    [Fact]
    public async Task Given_WindowSilenceWithDroppedErrors_When_HandlerRuns_Then_RejectOutcome()
    {
        var fixture = await HandlerFixture.CreateAsync(item: "C08", configuration: "C1");
        var capture = SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName], 134217728);
        var repeat = WithSample(capture.Repeats[0], 64, 1);
        var silence = SingleActionFixture.NoOutcomeRepeat(action: repeat.Action);
        string native = System.Text.Encoding.UTF8.GetString(Convert.FromBase64String(silence.Statistics[0].RawBase64))
            .Replace(silence.ClientId, repeat.ClientId, StringComparison.Ordinal);
        capture.Repeats[0] = repeat with
        {
            Result = silence.Result, ElapsedMs = silence.ElapsedMs, TerminalUnixMs = silence.TerminalUnixMs,
            Statistics = [silence.Statistics[0] with { RawBase64 = Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(native)) }]
        };
        AssertInvalidOutcome(await JudgeCaptureAsync(fixture, capture, "invalid"));
    }

    private static void AssertInvalidOutcome(SingleActionCandidate candidate)
    {
        Assert.Equal("invalid", candidate.Repeats[0].Status);
        Assert.Equal("p7_outcome_record", Assert.Single(candidate.Repeats[0].Reasons));
        Assert.Null(candidate.Repeats[0].OutcomeClass);
        Assert.All(candidate.Repeats[1..], r => Assert.Equal("complete_valid", r.Status));
    }

    [Theory]
    [InlineData("terminal")]
    [InlineData("statistics")]
    [InlineData("completion")]
    public async Task Given_DroppedErrors_When_EvidenceIsMissing_Then_StillIncomplete(string missing)
    {
        var fixture = await HandlerFixture.CreateAsync();
        var capture = SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName], 134217728);
        var repeat = WithSample(capture.Repeats[0], 64, 1);
        if (missing == "completion")
            fixture.Store.Files[fixture.CompletionName] = SingleActionWire.Write(SingleActionFixture.Completion() with { HandlerExitCode = 1 }, 65536);
        else
            repeat = repeat with { Statistics = [] };
        if (missing == "terminal")
            repeat = repeat with { Terminal = false, TerminalUnixMs = null, ElapsedMs = 330000, Result = SingleActionFixture.Json("null") };
        capture.Repeats[0] = repeat;
        var candidate = await JudgeCaptureAsync(fixture, capture, "incomplete");
        Assert.Equal("incomplete", candidate.Repeats[0].Status);
        if (missing == "completion")
            Assert.All(candidate.Repeats, r => { Assert.Equal("incomplete", r.Status); Assert.Equal("p2_completion", Assert.Single(r.Reasons)); });
        else
        {
            string[] reasons = missing == "terminal" ? ["p4_no_terminal_outcome", "p6_broker_count"] : ["p6_broker_count"];
            Assert.Equal(reasons, candidate.Repeats[0].Reasons);
            Assert.All(candidate.Repeats[1..], r => Assert.Equal("complete_valid", r.Status));
        }
    }

    [Theory]
    [InlineData("C08","C1")][InlineData("F04","C2")]
    public async Task Given_CommittedWindowRuleWithFiveNoOutcomes_When_HandlerRuns_Then_ValidDeterministicCandidateAndReceipt(string item,string configuration)
    {
        var fixture=await HandlerFixture.CreateAsync(item:item,configuration:configuration);
        var capture=SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName],134217728);
        for(int i=0;i<capture.Repeats.Length;i++)
        {
            var repeat=capture.Repeats[i];var noOutcome=SingleActionFixture.NoOutcomeRepeat(repeat.Repeat,repeat.Action);
            string native=System.Text.Encoding.UTF8.GetString(Convert.FromBase64String(noOutcome.Statistics[0].RawBase64)).Replace(noOutcome.ClientId,repeat.ClientId,StringComparison.Ordinal);
            capture.Repeats[i]=noOutcome with{ClientId=repeat.ClientId,Settings=repeat.Settings,OmittedKeys=repeat.OmittedKeys,Statistics=[noOutcome.Statistics[0] with{RawBase64=Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(native))}]};
        }
        fixture.Store.Files[fixture.CaptureName]=SingleActionWire.Write(capture,134217728);
        Assert.Equal(0,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal(item,candidate.ScenarioId);Assert.Equal(configuration,candidate.ConfigurationId);Assert.Equal("complete_valid",candidate.Status);Assert.True(candidate.Deterministic);Assert.Equal(new SingleActionOutcome("no_outcome",null,null,null),candidate.OutcomeClass);Assert.False(candidate.SecurityFinding);
        Assert.Equal(5,candidate.Repeats.Length);Assert.All(candidate.Repeats,r=>{Assert.Equal("complete_valid",r.Status);Assert.Empty(r.Reasons);Assert.Equal(candidate.OutcomeClass,r.OutcomeClass);Assert.Equal(0,r.BrokerCount);Assert.Equal(120,r.StatisticsReference!.NativeTime);});
        Assert.All(SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName],134217728).Repeats,r=>Assert.Equal(0,r.ClientErrorsDropped));
        if(item=="C08"){Assert.NotNull(candidate.ItemAssessment);Assert.Null(candidate.ItemAssessment.Verdict);Assert.Equal("missing_configuration",candidate.ItemAssessment.Reason);}else Assert.Null(candidate.ItemAssessment);
        Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));fixture.Completion.MarkReturned(fixture.Options,0,CancellationToken.None,CancellationToken.None);
        Assert.True(fixture.Completion.TryGetBlobReceipt(out string container,out string name,out byte[] receipt));Assert.Equal("verifier",container);Assert.Equal(fixture.Prefix+"judge-completion.json",name);Assert.Equal(fixture.Prefix+"candidate.json",SingleActionWire.Read<SingleActionJudgeReceipt>(receipt,65536).CandidateName);
    }
    [Theory]
    [InlineData("valid","complete_valid",null)][InlineData("zero_registration","invalid","p1_registration")][InlineData("two_registrations","invalid","p1_registration")][InlineData("listing_incomplete","invalid","p1_registration")]
    [InlineData("missing_completion","incomplete","p2_completion")][InlineData("false_cleanup","incomplete","p2_completion")][InlineData("exit1","incomplete","p2_completion")][InlineData("exit-1","incomplete","p2_completion")][InlineData("exit2","incomplete","p2_completion")]
    [InlineData("malformed_capture","invalid","p3_capture_file")][InlineData("missing_capture","invalid","p3_capture_file")][InlineData("restored_omission","invalid","p5_configuration_fidelity")]
    public async Task Given_CapturedArtifacts_When_HandlerRuns_Then_IndependentResolutionAndDiagnosticCandidate(string mutation,string status,string? reason)
    {
        var fixture=await HandlerFixture.CreateAsync();
        if(mutation=="zero_registration")fixture.Store.Registrations=[];
        if(mutation=="two_registrations")fixture.Store.Registrations.Add(fixture.Prefix+"registrations/other.json");
        if(mutation=="listing_incomplete")fixture.Store.ListingComplete=false;
        if(mutation=="missing_completion")fixture.Store.Files.Remove(fixture.CompletionName);
        if(mutation is "false_cleanup" or "exit1" or "exit-1" or "exit2")
        {
            var c=SingleActionFixture.Completion();c=mutation switch{"false_cleanup"=>c with{CleanupCompleted=false},"exit1"=>c with{HandlerExitCode=1},"exit-1"=>c with{HandlerExitCode=-1},_=>c with{HandlerExitCode=2}};fixture.Store.Files[fixture.CompletionName]=SingleActionWire.Write(c,65536);
        }
        if(mutation=="malformed_capture")fixture.Store.Files[fixture.CaptureName]="{}"u8.ToArray();
        if(mutation=="missing_capture")fixture.Store.Files.Remove(fixture.CaptureName);
        if(mutation=="restored_omission")
        {
            var capture=SingleActionWire.Read<SingleActionCapture>(fixture.Store.Files[fixture.CaptureName],134217728);capture.Repeats[0].Settings["transactional.id"]="restored";fixture.Store.Files[fixture.CaptureName]=SingleActionWire.Write(capture,134217728);
        }
        Assert.Equal(status=="complete_valid"?0:1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        string name=SingleActionPaths.Candidate("run1","B01","C0");var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[name]);Assert.Equal(status,candidate.Status);Assert.Equal(5,candidate.Repeats.Length);
        if(reason is not null)Assert.Contains(candidate.Repeats,r=>r.Reasons.Contains(reason,StringComparer.Ordinal));
        Assert.Null(candidate.ItemAssessment);
        Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));
        fixture.Completion.MarkReturned(fixture.Options,status=="complete_valid"?0:1,CancellationToken.None,CancellationToken.None);
        bool receiptPresent=fixture.Completion.TryGetBlobReceipt(out string container,out string receiptName,out byte[] receiptBytes);Assert.Equal(status=="complete_valid",receiptPresent);
        if(status=="complete_valid")
        {
            Assert.Equal("verifier",container);Assert.Equal(fixture.Prefix+"judge-completion.json",receiptName);
            var receipt=SingleActionWire.Read<SingleActionJudgeReceipt>(receiptBytes,65536);Assert.Equal(name,receipt.CandidateName);Assert.True(receipt.CleanupCompleted);Assert.Equal(0,receipt.HandlerExitCode);
        }
    }
    [Fact]
    public async Task Given_CandidateUploadFailure_When_HandlerRuns_Then_NoFinalReceipt()
    {
        var fixture=await HandlerFixture.CreateAsync();fixture.Store.FailWrite=true;await Assert.ThrowsAsync<IOException>(()=>fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));
    }
    [Fact]
    public async Task Given_CandidatePublishedButCleanupFails_When_FinalReceiptQueried_Then_Suppressed()
    {
        var fixture=await HandlerFixture.CreateAsync();await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken);fixture.Completion.MarkReturned(fixture.Options,0,CancellationToken.None,CancellationToken.None);fixture.Completion.MarkFailed();Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));Assert.Contains(fixture.Prefix+"candidate.json",fixture.Store.Files.Keys);
    }

    [Theory]
    [InlineData(9999,"complete_valid")][InlineData(10000,"invalid")][InlineData(10001,"invalid")]
    public async Task Given_ListingIoBudget_When_HandlerRuns_Then_ExactMonotonicBoundary(int milliseconds,string status)
    {
        var clock=new IoClock();var fixture=await HandlerFixture.CreateAsync(clock);
        fixture.Store.OnList=()=>clock.Timestamp+=milliseconds;
        Assert.Equal(status=="complete_valid"?0:1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var result=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);Assert.Equal(status,result.Status);
        if(status=="invalid")Assert.All(result.Repeats,r=>Assert.Contains("p1_registration",r.Reasons));
    }
    [Fact]
    public async Task Given_LiteralFiveSlotAssignedFixture_When_HandlerRuns_Then_CompleteValidAndSecurityObservation()
    {
        var fixture=await HandlerFixture.CreateAsync(item:"F04",configuration:"C2");
        Assert.Equal(0,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal("complete_valid",candidate.Status);Assert.All(candidate.Repeats,repeat=>Assert.Empty(repeat.Reasons));Assert.True(candidate.SecurityFinding);
    }
    [Theory]
    [MemberData(nameof(SingleActionRepeatJudgementTests.MalformedMatchedFields),MemberType=typeof(SingleActionRepeatJudgementTests))]
    public async Task Given_RawNullOrWrongKindMatchedField_When_HandlerRuns_Then_P7DiagnosticCandidatePublished(string field,string raw)
    {
        var fixture=await HandlerFixture.CreateAsync(item:"F04",configuration:"C2");
        var capture=System.Text.Json.Nodes.JsonNode.Parse(fixture.Store.Files[fixture.CaptureName])!;
        capture["repeats"]![0]!["matched"]![field]=System.Text.Json.Nodes.JsonNode.Parse(raw);
        fixture.Store.Files[fixture.CaptureName]=System.Text.Encoding.UTF8.GetBytes(capture.ToJsonString());
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal("invalid",candidate.Status);Assert.Equal("invalid",candidate.Repeats[0].Status);Assert.Contains("p7_outcome_record",candidate.Repeats[0].Reasons);
        Assert.DoesNotContain("p3_capture_file",candidate.Repeats[0].Reasons);Assert.Null(candidate.Repeats[0].OutcomeClass);
        Assert.All(candidate.Repeats[1..],repeat=>Assert.Equal("complete_valid",repeat.Status));
        fixture.Completion.MarkReturned(fixture.Options,1,CancellationToken.None,CancellationToken.None);Assert.False(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));
    }

    [Theory]
    [InlineData("../escape")][InlineData("/absolute")][InlineData("bad\\pod")][InlineData("wrong-marker-binding")][InlineData("wrong-job")][InlineData("wrong-source")]
    public async Task Given_RejectedRegistrationWithFixedPathValidatingStore_When_HandlerRuns_Then_NoDependentReadAndFiveP1DiagnosticSlots(string mutation)
    {
        var fixture=await HandlerFixture.CreateAsync();string marker=fixture.Store.Registrations[0];
        var registration=SingleActionWire.Read<SingleActionRegistration>(fixture.Store.Files[marker],65536);
        if(mutation=="wrong-job")registration=registration with{JobName="other"};
        else if(mutation=="wrong-source")registration=registration with{SourceCommit=new string('2',40)};
        else
        {
            string pod=mutation=="wrong-marker-binding"?registration.JobName+"-other":mutation;
            registration=registration with{PodName=pod,Identity=registration.Identity with{InstanceId=pod}};
        }
        fixture.Store.Files[marker]=SingleActionWire.Write(registration,65536);
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        Assert.Equal(new[]{marker},fixture.Store.Reads.Select(read=>read.Name));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal("invalid",candidate.Status);Assert.Equal(5,candidate.Repeats.Length);Assert.All(candidate.Repeats,repeat=>{Assert.Equal("invalid",repeat.Status);Assert.Contains("p1_registration",repeat.Reasons);});
    }
    [Theory]
    [InlineData("../escape.json")][InlineData("bad\\pod.json")][InlineData("nested/pod.json")][InlineData(".json")][InlineData("..json")][InlineData("pod..json")][InlineData("pod?.json")][InlineData("pod.JSON")][InlineData("outside-prefix")]
    public async Task Given_MalformedRegistrationMarkerPath_When_HandlerRuns_Then_StoreReadNeverInvokedAndP1CandidatePublished(string mutation)
    {
        var fixture=await HandlerFixture.CreateAsync();fixture.Store.Registrations=[mutation=="outside-prefix"?"other/registrations/pod.json":fixture.Prefix+"registrations/"+mutation];
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));Assert.Empty(fixture.Store.Reads);
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);Assert.Equal("invalid",candidate.Status);Assert.Equal(5,candidate.Repeats.Length);Assert.All(candidate.Repeats,repeat=>Assert.Contains("p1_registration",repeat.Reasons));
    }
    [Fact]
    public async Task Given_ValidFixedPaths_When_HandlerReads_Then_ExactArtifactBoundsSupplied()
    {
        var fixture=await HandlerFixture.CreateAsync();Assert.Equal(0,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        Assert.Equal(new long[]{65536,134217728,65536},fixture.Store.Reads.Select(read=>read.Maximum));
        Assert.Equal(new[]{fixture.Store.Registrations[0],fixture.CaptureName,fixture.CompletionName},fixture.Store.Reads.Select(read=>read.Name));
    }

    [Theory]
    [InlineData(0,false)][InlineData(1,true)][InlineData(2,true)][InlineData(252,true)][InlineData(253,true)][InlineData(254,false)]
    public async Task Given_RegistrationMarkerPodLengthBoundary_When_HandlerRuns_Then_OnlyBoundedNamesRead(int length,bool readExpected)
    {
        var fixture=await HandlerFixture.CreateAsync();byte[] registration=fixture.Store.Files[fixture.Store.Registrations[0]];
        string marker=fixture.Prefix+"registrations/"+new string('a',length)+".json";fixture.Store.Registrations=[marker];fixture.Store.Files[marker]=registration;
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));Assert.Equal(readExpected?1:0,fixture.Store.Reads.Count);
        Assert.All(SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]).Repeats,repeat=>Assert.Contains("p1_registration",repeat.Reasons));
    }
    [Theory]
    [InlineData("registration",65535,"complete_valid")][InlineData("registration",65536,"complete_valid")][InlineData("registration",65537,"invalid")]
    [InlineData("completion",65535,"complete_valid")][InlineData("completion",65536,"complete_valid")][InlineData("completion",65537,"incomplete")]
    public async Task Given_MetadataArtifactByteBoundary_When_HandlerReads_Then_FixedStoreLimitBecomesOwningDiagnostic(string artifact,int length,string status)
    {
        var fixture=await HandlerFixture.CreateAsync();string name=artifact=="registration"?fixture.Store.Registrations[0]:fixture.CompletionName;byte[] content=fixture.Store.Files[name];
        fixture.Store.Files[name]=[..content,..Enumerable.Repeat((byte)' ',length-content.Length)];
        Assert.Equal(status=="complete_valid"?0:1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);Assert.Equal(status,candidate.Status);
        if(status!="complete_valid")Assert.All(candidate.Repeats,repeat=>Assert.Contains(artifact=="registration"?"p1_registration":"p2_completion",repeat.Reasons));
    }
    public static TheoryData<string,string> MalformedArtifacts
    {
        get
        {
            var cases=new TheoryData<string,string>();
            foreach(string artifact in new[]{"registration","capture","completion"})foreach(string mutation in new[]{"empty","malformed","invalid_utf8","null","array","unknown","duplicate"})cases.Add(artifact,mutation);
            return cases;
        }
    }
    [Theory]
    [MemberData(nameof(MalformedArtifacts))]
    public async Task Given_MalformedArtifact_When_HandlerReads_Then_OwningDiagnosticCandidateStillPublished(string artifact,string mutation)
    {
        var fixture=await HandlerFixture.CreateAsync();string name=artifact switch{"registration"=>fixture.Store.Registrations[0],"capture"=>fixture.CaptureName,_=>fixture.CompletionName};byte[] original=fixture.Store.Files[name];
        string text=System.Text.Encoding.UTF8.GetString(original);var node=System.Text.Json.Nodes.JsonNode.Parse(original)!;node["unknown"]=1;
        fixture.Store.Files[name]=mutation switch{"empty"=>[],"malformed"=>"{"u8.ToArray(),"invalid_utf8"=>[0xff],"null"=>"null"u8.ToArray(),"array"=>"[]"u8.ToArray(),"unknown"=>System.Text.Encoding.UTF8.GetBytes(node.ToJsonString()),_=>System.Text.Encoding.UTF8.GetBytes(text.Replace("\"schema_version\":1","\"schema_version\":1,\"schema_version\":1",StringComparison.Ordinal))};
        Assert.Equal(1,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);
        Assert.Equal(artifact=="completion"?"incomplete":"invalid",candidate.Status);Assert.All(candidate.Repeats,repeat=>Assert.Contains(artifact switch{"registration"=>"p1_registration","capture"=>"p3_capture_file",_=>"p2_completion"},repeat.Reasons));
    }
    [Theory]
    [InlineData(0,true)][InlineData(65535,true)][InlineData(65536,true)][InlineData(65537,false)]
    public async Task Given_SeedSourceFileByteBoundary_When_Read_Then_BoundedBytesOrFormatFailure(int length,bool accepted)
    {
        string path=Path.GetTempFileName();
        try
        {
            await File.WriteAllBytesAsync(path,new byte[length],TestContext.Current.CancellationToken);var source=new SingleActionSeedSource();
            if(accepted)Assert.Equal(length,(await source.ReadAsync(path,TestContext.Current.CancellationToken))!.Length);
            else await Assert.ThrowsAsync<FormatException>(()=>source.ReadAsync(path,TestContext.Current.CancellationToken));
        }
        finally{File.Delete(path);}
    }
    [Fact]
    public async Task Given_AbsentSeedFile_When_Read_Then_NoInventedReceipt()=>Assert.Null(await new SingleActionSeedSource().ReadAsync(Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N")),TestContext.Current.CancellationToken));

    [Fact]
    public async Task Given_CompleteValidNondeterministicCapture_When_HandlerRuns_Then_ZeroExitAndSuccessfulReceiptWithoutOutcomeClass()
    {
        var fixture=await HandlerFixture.CreateAsync();MutateCapture(fixture,"nondeterministic");
        Assert.Equal(0,await fixture.Handler.ExecuteAsync(TestContext.Current.CancellationToken));
        var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);Assert.Equal("complete_valid",candidate.Status);Assert.False(candidate.Deterministic);Assert.Null(candidate.OutcomeClass);
        fixture.Completion.MarkReturned(fixture.Options,0,CancellationToken.None,CancellationToken.None);Assert.True(fixture.Completion.TryGetBlobReceipt(out _,out _,out _));
    }
    [Theory]
    [InlineData("valid","complete_valid",0,true)][InlineData("invalid","invalid",1,false)][InlineData("incomplete","incomplete",1,false)][InlineData("nondeterministic","complete_valid",0,true)]
    [InlineData("security_incomplete","incomplete",1,false)][InlineData("security_capture_limit","incomplete",1,false)]
    public async Task Given_ActualSingleActionHandlerOutcome_When_ProcessStopsAndDisposes_Then_Adr017ExitAndSuccessReceiptContract(string mutation,string status,int expectedExit,bool expectedReceipt)
    {
        bool security=mutation.StartsWith("security_",StringComparison.Ordinal);var fixture=await HandlerFixture.CreateAsync(item:security?"F04":"B01",configuration:security?"C1":"C0");
        if(mutation=="incomplete"||security)fixture.Store.Files.Remove(fixture.CompletionName);
        if(mutation is "invalid" or "nondeterministic" or "security_capture_limit")MutateCapture(fixture,mutation);
        var publisher=new ProcessReceiptPublisher(fixture.Store.Events);
        int exit=await Program.RunAsync(ProcessArguments(fixture),services=>
        {
            services.RemoveAll<IHostedService>();
            foreach(var descriptor in services.Where(item=>item.ServiceType.Name is "IConfigureTracerProviderBuilder" or "IConfigureMeterProviderBuilder" or "IConfigureLoggerProviderBuilder").ToArray())services.Remove(descriptor);
            services.RemoveAll<IVerifierModeHandler>();services.AddSingleton<IVerifierModeHandler>(fixture.Handler);
            services.RemoveAll<VerifierCompletionState>();services.AddSingleton(fixture.Completion);
            services.RemoveAll<ICompletionReceiptPublisher>();services.AddSingleton<ICompletionReceiptPublisher>(publisher);
            services.AddSingleton<IHostedService>(_=>new ProcessCleanup(fixture.Store.Events));
        }).WaitAsync(TimeSpan.FromSeconds(10),TestContext.Current.CancellationToken);
        Assert.Equal(expectedExit,exit);var candidate=SingleActionCandidateCodec.Read(fixture.Store.Files[fixture.Prefix+"candidate.json"]);Assert.Equal(status,candidate.Status);Assert.Equal(security,candidate.SecurityFinding);
        Assert.Equal(expectedReceipt?1:0,publisher.Calls);Assert.Equal(expectedReceipt?SuccessfulProcessEvents:DiagnosticProcessEvents,fixture.Store.Events);
        if(expectedReceipt)
        {
            var receipt=SingleActionWire.Read<SingleActionJudgeReceipt>(publisher.Bytes!,65536);Assert.Equal(0,receipt.HandlerExitCode);Assert.True(receipt.CleanupCompleted);Assert.Equal(fixture.Prefix+"candidate.json",receipt.CandidateName);
        }
        else Assert.Null(publisher.Bytes);
        if(security){Assert.All(candidate.Repeats,repeat=>Assert.Contains("p2_completion",repeat.Reasons));Assert.Contains(candidate.Repeats,repeat=>repeat.OutcomeClass?.Result=="success");}
        if(mutation=="nondeterministic"){Assert.False(candidate.Deterministic);Assert.Null(candidate.OutcomeClass);}
    }
    private static void MutateCapture(HandlerFixture fixture,string mutation)
    {
        var capture=System.Text.Json.Nodes.JsonNode.Parse(fixture.Store.Files[fixture.CaptureName])!;
        if(mutation=="invalid")capture["repeats"]![0]!["settings"]!["transactional.id"]="restored";
        else if(mutation=="security_capture_limit")capture["repeats"]![0]!["diagnostics"]=new System.Text.Json.Nodes.JsonArray("capture_limit");
        else
        {
            capture["repeats"]![0]!["result"]="error";
            capture["repeats"]![0]!["error"]=System.Text.Json.Nodes.JsonNode.Parse("{\"code\":29,\"is_fatal\":false,\"origin\":\"local\",\"reason\":\"synthetic\"}");
        }
        fixture.Store.Files[fixture.CaptureName]=System.Text.Encoding.UTF8.GetBytes(capture.ToJsonString());
    }
    private static string[] ProcessArguments(HandlerFixture fixture)
    {
        var values=SingleActionHostOptionsTests.Values();values["Verifier:ScenarioId"]=fixture.Options.ScenarioId;values["Verifier:ConfigurationId"]=fixture.Options.ConfigurationId;values["Verifier:JobName"]=fixture.Options.JobName;values["Verifier:CapturePrefix"]=fixture.Prefix;
        if(fixture.Options.ScenarioId=="F04"){values["Verifier:SeedReceiptPath"]="/run/seed/receipt.json";values["Verifier:SeedPodIdentityPath"]="/run/seed/pod.json";}
        values["AZURE_TENANT_ID"]="tenant-id";values["AZURE_CLIENT_ID"]="workload-client";values["AZURE_FEDERATED_TOKEN_FILE"]="/tmp/token";
        values["Telemetry:ConnectionString"]="InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=https://localhost/";values["Telemetry:ServiceName"]="Parchwell.Verifier";values["Telemetry:ServiceInstanceId"]="judge-pod";values["Telemetry:ScenarioId"]=fixture.Options.ScenarioId;values["Telemetry:RunId"]="run1";
        return values.Select(pair=>"--"+pair.Key+"="+pair.Value).ToArray();
    }
    private sealed class ProcessReceiptPublisher(List<string> events):ICompletionReceiptPublisher
    {
        internal int Calls {get;private set;}
        internal byte[]? Bytes {get;private set;}
        public Task PublishAsync(VerifierHostOptions options,string container,string name,byte[] bytes,CancellationToken cancellationToken)
        {
            Calls++;Bytes=bytes;events.Add("receipt");return Task.CompletedTask;
        }
    }
    private sealed class ProcessCleanup(List<string> events):IHostedService,IDisposable
    {
        public Task StartAsync(CancellationToken cancellationToken)=>Task.CompletedTask;
        public Task StopAsync(CancellationToken cancellationToken){events.Add("stop");return Task.CompletedTask;}
        public void Dispose()=>events.Add("dispose");
    }

    internal sealed class IoClock:TimeProvider
    {
        internal long Timestamp {get;set;}
        public override long TimestampFrequency=>1000;
        public override long GetTimestamp()=>Timestamp;
        // Timers never fire, so only comparisons of the elapsed time the test sets can decide a budget.
        public override ITimer CreateTimer(TimerCallback callback,object? state,TimeSpan dueTime,TimeSpan period)
        {
            ArgumentNullException.ThrowIfNull(callback);
            return new InertTimer();
        }
        private sealed class InertTimer:ITimer
        {
            public bool Change(TimeSpan dueTime,TimeSpan period)=>true;
            public void Dispose(){}
            public ValueTask DisposeAsync()=>ValueTask.CompletedTask;
        }
    }

    internal sealed class HandlerFixture
    {
        internal Store Store {get;}=new();
        internal VerifierCompletionState Completion {get;}=new();
        internal VerifierHostOptions Options {get;}=new(){Mode="single-action-judge",RunId="run1",ScenarioId="B01",ConfigurationId="C0",SourceCommit=SingleActionFixture.Source,VerifierCommit=SingleActionFixture.Source,JobName="run1-b01-c0-single-judge",PodName="judge-pod",PodUid="judge-uid",NamespaceName="synthetic-namespace",LoadGenImage="x@sha256:"+new string('1',64),VerifierImage="x@sha256:"+new string('2',64),EnrichmentImage="x@sha256:"+new string('3',64)};
        internal string Prefix=>SingleActionPaths.Prefix(Options.RunId!,Options.ScenarioId!,Options.ConfigurationId!);
        private string CapturePod=>SingleActionPaths.CaptureJob(Options.RunId!,Options.ScenarioId!,Options.ConfigurationId!)+"-abc";
        internal string CaptureName=>Prefix+$"instances/{CapturePod}/capture.json";
        internal string CompletionName=>Prefix+$"instances/{CapturePod}/completion.json";
        internal SingleActionHandler Handler {get;private set;}=null!;
        internal static async Task<HandlerFixture> CreateAsync(TimeProvider? clock=null,string item="B01",string configuration="C0")
        {
            var fixture=new HandlerFixture();string root=FindRoot();var loader=new ScenarioLoader(new FileSystemScenarioSource(root),Microsoft.Extensions.Options.Options.Create(new ScenarioLoadOptions{MaxDocumentCharacters=65536,MaxNestingDepth=32,MaxScalarCharacters=65536,MaxParserEvents=20000}));
            fixture.Options.ScenarioId=item;fixture.Options.ConfigurationId=configuration;fixture.Options.JobName=SingleActionPaths.JudgeJob("run1",item,configuration);
            var loaded=await loader.LoadAsync(item,TestContext.Current.CancellationToken);var declaration=loaded.Definition.SingleAction!.Configurations[configuration];
            var registration=SingleActionFixture.Registration() with{Identity=new(item,configuration,"run1",fixture.CapturePod),JobName=SingleActionPaths.CaptureJob("run1",item,configuration),PodName=fixture.CapturePod};
            var capture=SingleActionFixture.Capture() with{Identity=registration.Identity,JobName=registration.JobName,PodName=registration.PodName};
            foreach(var repeat in capture.Repeats)
            {
                string client=$"{fixture.CapturePod}-r{repeat.Repeat}";
                var services=new ServiceCollection();
                foreach(var role in loaded.Definition.Roles)services.AddParchwellKafka(role,o=>{o.NamespaceName="synthetic-namespace";o.ClientId=client;o.EnrichmentGroupId=$"single-action-run1-{item.ToLowerInvariant()}-{configuration.ToLowerInvariant()}";});
                using var provider=services.BuildServiceProvider();
                var resolved=new ScenarioResolver(provider.GetRequiredService<KafkaConfigurationFactory>()).Resolve(loaded).Configurations[configuration].Roles[declaration.Role];
                var statistic=SingleActionFixture.Statistic(client,1,1,1);
                if(declaration.Action is "subscribe" or "assign_consume")statistic=statistic with{RawBase64=Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(System.Text.Encoding.UTF8.GetString(Convert.FromBase64String(statistic.RawBase64)).Replace("producer","consumer",StringComparison.Ordinal)))};
                capture.Repeats[repeat.Repeat-1]=repeat with{ClientId=client,Action=declaration.Action,Matched=declaration.Action=="assign_consume"?SingleActionFixture.Matched():SingleActionFixture.Json("null"),Statistics=[statistic],Settings=resolved.Settings.ToDictionary(p=>p.Key,p=>p.Value.Value,StringComparer.Ordinal),OmittedKeys=resolved.Omissions.Select(o=>o.Key).Concat(resolved.ScenarioOmissions.Select(o=>o.Key)).Order(StringComparer.Ordinal).ToArray()};
            }
            var completed=SingleActionFixture.Completion() with{Identity=registration.Identity,JobName=registration.JobName,PodName=registration.PodName};
            string registrationName=fixture.Prefix+$"registrations/{fixture.CapturePod}.json";fixture.Store.Registrations=[registrationName];fixture.Store.Files[registrationName]=SingleActionWire.Write(registration,65536);fixture.Store.Files[fixture.CaptureName]=SingleActionWire.Write(capture,134217728);fixture.Store.Files[fixture.CompletionName]=SingleActionWire.Write(completed,65536);
            var seed=new MemorySeed();
            if(item=="F04")
            {
                fixture.Options.SeedReceiptPath="/run/seed/receipt.json";fixture.Options.SeedPodIdentityPath="/run/seed/pod.json";
                seed.Files[fixture.Options.SeedReceiptPath]=SingleActionWire.Write(SingleActionFixture.Seed(),65536);seed.Files[fixture.Options.SeedPodIdentityPath]=SingleActionWire.Write(SingleActionFixture.SeedPod(),65536);
            }
            fixture.Handler=new(Microsoft.Extensions.Options.Options.Create(fixture.Options),fixture.Store,fixture.Store,loader,seed,new SingleActionScenarioResolver(Microsoft.Extensions.Options.Options.Create(fixture.Options)),clock??TimeProvider.System,fixture.Completion);return fixture;
        }
        private static string FindRoot(){DirectoryInfo? directory=new(AppContext.BaseDirectory);while(directory is not null&&!File.Exists(Path.Combine(directory.FullName,"Parchwell.slnx")))directory=directory.Parent;return directory?.FullName??throw new DirectoryNotFoundException();}
    }
    private sealed class MemorySeed:ISingleActionSeedSource
    {
        internal Dictionary<string,byte[]> Files {get;}=new(StringComparer.Ordinal);
        public Task<byte[]?> ReadAsync(string path,CancellationToken cancellationToken)=>Task.FromResult(Files.GetValueOrDefault(path));
    }
    internal sealed class Store:IProducerArtifactStore,IVerifierArtifactStore
    {
        internal Dictionary<string,byte[]> Files {get;}=new(StringComparer.Ordinal);
        internal List<string> Registrations {get;set;}=[];
        internal bool ListingComplete {get;set;}=true;
        internal bool FailWrite {get;set;}
        internal Action? OnList {get;set;}
        internal List<(string Name,long Maximum)> Reads {get;}=[];
        internal List<string> Events {get;}=[];
        public Task<BlobListing> ListAsync(string prefix,CancellationToken cancellationToken){OnList?.Invoke();return Task.FromResult(new BlobListing(Registrations,1,ListingComplete));}
        public Task<byte[]?> ReadAsync(string name,CancellationToken cancellationToken)=>ReadBoundedAsync(name,long.MaxValue,cancellationToken);
        public Task<byte[]?> ReadBoundedAsync(string name,long maximumBytes,CancellationToken cancellationToken)
        {
            ArgumentException.ThrowIfNullOrWhiteSpace(name);
            // Reproduce the real producer Blob store's path checks at the same IO boundary.
            if(name.StartsWith('/')||name.Contains("..",StringComparison.Ordinal)||name.Contains('\\'))throw new ArgumentException("producer_blob_name_not_fixed",nameof(name));
            Reads.Add((name,maximumBytes));byte[]? bytes=Files.GetValueOrDefault(name);
            if(bytes is not null&&bytes.LongLength>maximumBytes)throw new InvalidDataException("verifier_input_byte_limit_exceeded");
            return Task.FromResult(bytes);
        }
        public Task CreateAsync(string name,byte[] content,CancellationToken cancellationToken){if(FailWrite)throw new IOException("synthetic_write_failure");Files.Add(name,content);Events.Add("candidate");return Task.CompletedTask;}
    }
}
