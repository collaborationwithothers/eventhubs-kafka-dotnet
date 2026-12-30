using System.Text;
using Parchwell.Verifier.VerifyRun.SingleAction;
using Xunit;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.SingleAction;

public sealed class ProbeV2ConnectionJudgementTests
{
    private static readonly string[] A05Labels = ["H_blocked_path","H_port_9092"], A06Labels = ["H_tcp_open","H_kafka_refused"];

    [Theory]
    [InlineData("C0","valid",null)]
    [InlineData("C0","missing","v2_connection")][InlineData("C0","oversized","v2_connection")][InlineData("C0","extra_key","v2_connection")]
    [InlineData("C0","pod_uid","v2_connection")][InlineData("C0","port","v2_connection")][InlineData("C0","resolution_failed","v2_connection")]
    [InlineData("C0","no_address","v2_connection")][InlineData("C0","attempt_failed","v2_connection")]
    [InlineData("C0","public","v2_connection_path")][InlineData("C0","timed_out","v2_connection_path")]
    [InlineData("C1","timed_out",null)][InlineData("C1","one_of_two_connected","v2_connection_path")]
    [InlineData("C1","one_delivered","v2_connection_path")][InlineData("C1","five_delivered","v2_connection_path")]
    public void Given_A05Record_When_Judged_Then_EachProblemIsNamed(string configuration,string mutation,string? reason) =>
        AssertReason("A05",configuration,mutation,reason);

    [Theory]
    [InlineData("public",null)][InlineData("one_of_two_private","v2_connection_path")][InlineData("other","v2_connection_path")]
    public void Given_A06Record_When_Judged_Then_EveryAddressMustBePublic(string mutation,string? reason) => AssertReason("A06","C1",mutation,reason);

    [Theory]
    [InlineData("schema_version")][InlineData("mode")][InlineData("synthetic")][InlineData("run_id")][InlineData("scenario_id")]
    [InlineData("configuration_id")][InlineData("stage")][InlineData("source_commit")][InlineData("job_name")][InlineData("pod_name")]
    [InlineData("service_account")][InlineData("ordinal")][InlineData("address_family")][InlineData("address_class")]
    [InlineData("outcome")][InlineData("elapsed_ms")][InlineData("attempt_count")][InlineData("malformed")][InlineData("no_pod")]
    public void Given_RecordThatIsNotThisStagesClosedShape_When_Judged_Then_ItIsUnusable(string field)
    {
        var options = Options("A05","C0"); var evidence = ProbeV2Fixture.Evidence(options);
        var record = Record(options,evidence,[Attempt()]);
        var changed = field switch
        {
            "schema_version" => record with { SchemaVersion = 2 }, "mode" => record with { Mode = "other" }, "synthetic" => record with { Synthetic = false },
            "run_id" => record with { RunId = "run2" }, "scenario_id" => record with { ScenarioId = "A06" }, "configuration_id" => record with { ConfigurationId = "C1" },
            "stage" => record with { Stage = "read" }, "source_commit" => record with { SourceCommit = new string('2',40) }, "job_name" => record with { JobName = "other" },
            "pod_name" => record with { PodName = "other" }, "service_account" => record with { ServiceAccount = "probe" },
            "ordinal" => record with { Attempts = [Attempt() with { Ordinal = 2 }] }, "address_family" => record with { Attempts = [Attempt() with { AddressFamily = "ipv5" }] },
            "address_class" => record with { Attempts = [Attempt() with { AddressClass = "secret" }] }, "outcome" => record with { Attempts = [Attempt() with { Outcome = "open" }] },
            "elapsed_ms" => record with { Attempts = [Attempt() with { ElapsedMs = -1 }] }, "attempt_count" => record with { AddressCount = 2 },
            _ => record
        };
        if (field == "no_pod") evidence[("C0","action")] = evidence[("C0","action")] with { Pod = null };
        byte[] bytes = field == "malformed" ? "[]"u8.ToArray() : ProbeV2Wire.Write(changed,65536);
        Assert.All(Judge(options,evidence,bytes).Repeats,row => Assert.Contains("v2_connection",row.Reasons));
    }

    [Theory]
    [InlineData("zero_elapsed",null)][InlineData("four_of_five",null)][InlineData("at_limit",null)][InlineData("ipv6",null)]
    public void Given_RecordAtABoundary_When_Judged_Then_ItIsUsable(string boundary,string? reason)
    {
        var options = Options("A05","C0"); var evidence = ProbeV2Fixture.Evidence(options);
        var record = Record(options,evidence,boundary == "four_of_five" ? Enumerable.Range(1,4).Select(x => Attempt(ordinal: x)).ToArray() :
            [Attempt() with { ElapsedMs = boundary == "zero_elapsed" ? 0 : 5, AddressFamily = boundary == "ipv6" ? "ipv6" : "ipv4" }]);
        if (boundary == "four_of_five") record = record with { AddressCount = 5 };
        byte[] bytes = ProbeV2Wire.Write(record,65536);
        if (boundary == "at_limit") bytes = Pad(bytes,65536);
        Assert.Equal(reason is null ? "complete_valid" : "incomplete",Judge(options,evidence,bytes).Status);
    }

    [Theory]
    [InlineData("B08")][InlineData("E01")][InlineData("F06")]
    public void Given_OtherItem_When_Judged_Then_NoConnectionReasonIsAdded(string item)
    {
        var candidate = ProbeV2Fixture.Candidate(item);
        Assert.DoesNotContain(candidate.Repeats.SelectMany(x => x.Reasons),x => x is "v2_connection" or "v2_connection_path");
    }

    [Theory]
    [InlineData("refused","confirmed",null,"holds")]
    [InlineData("timed_out","confirmed",null,"holds")]
    [InlineData("unreachable","confirmed",null,"holds")]
    [InlineData("connected","contradicted",null,"contradicted")]
    [InlineData("c2_success","contradicted",null,"contradicted")]
    [InlineData("c0_error","untestable","failed_control","undecided")]
    [InlineData("c0_wrong_value","untestable","failed_control","undecided")]
    [InlineData("c1_success",null,"incomplete_configuration","undecided")]
    [InlineData("c0_unread",null,"incomplete_configuration","undecided")]
    [InlineData("c0_error_unconnected",null,"incomplete_configuration","undecided")]
    public void Given_A05Evidence_When_FinalBatchJudged_Then_AssessmentFollowsTheRules(string input,string? verdict,string? reason,string port)
    {
        var previous = new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal)
        {
            ["C0"] = Control("A05",input),
            ["C1"] = Batch("A05","C1",input == "c1_success",[Attempt("private","timed_out")])
        };
        string outcome = input is "connected" or "refused" or "unreachable" ? input : "timed_out";
        var result = Batch("A05","C2",input == "c2_success",[Attempt("private",outcome)],previous);
        Assert.Equal(verdict,result.ItemAssessment!.Verdict); Assert.Equal(reason,result.ItemAssessment.Reason);
        Assert.Equal(A05Labels.Order(StringComparer.Ordinal),result.ItemAssessment.Hypotheses.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(port == "undecided" ? "undecided" : "holds",result.ItemAssessment.Hypotheses["H_blocked_path"]);
        Assert.Equal(port,result.ItemAssessment.Hypotheses["H_port_9092"]);
        Assert.False(result.SecurityFinding);
    }

    [Theory]
    [InlineData("connected","confirmed",null,"holds","holds",false)]
    [InlineData("refused","contradicted",null,"contradicted","holds",false)]
    [InlineData("timed_out","untestable","public_path_not_reached","undecided","holds",false)]
    [InlineData("unreachable","untestable","public_path_not_reached","undecided","holds",false)]
    [InlineData("refused_and_connected","confirmed",null,"holds","holds",false)]
    [InlineData("success_public",null,"security_finding_requires_hari","undecided","undecided",true)]
    [InlineData("success_no_record",null,"security_finding_requires_hari","undecided","undecided",true)]
    [InlineData("success_mixed",null,"security_finding_requires_hari","undecided","undecided",true)]
    [InlineData("success_private",null,"incomplete_configuration","undecided","undecided",false)]
    [InlineData("c0_error","untestable","failed_control","undecided","undecided",false)]
    [InlineData("c0_unread",null,"incomplete_configuration","undecided","undecided",false)]
    [InlineData("c0_error_unconnected",null,"incomplete_configuration","undecided","undecided",false)]
    public void Given_A06Evidence_When_FinalBatchJudged_Then_AssessmentFollowsTheRules(string input,string? verdict,string? reason,string tcp,string kafka,bool security)
    {
        var previous = new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal) { ["C0"] = Control("A06",input) };
        ProbeV2ConnectionAttempt[]? attempts = input switch
        {
            "success_no_record" => null,
            "success_private" => [Attempt("private","connected")],
            "success_mixed" => [Attempt("private","connected"),Attempt("public","connected",2)],
            "refused_and_connected" => [Attempt("public","refused"),Attempt("public","connected",2)],
            "success_public" or "c0_error" or "c0_unread" or "c0_error_unconnected" => [Attempt("public","connected")],
            _ => [Attempt("public",input)]
        };
        var result = Batch("A06","C1",input.StartsWith("success_",StringComparison.Ordinal),attempts,previous);
        Assert.Equal(verdict,result.ItemAssessment!.Verdict); Assert.Equal(reason,result.ItemAssessment.Reason);
        Assert.Equal(A06Labels.Order(StringComparer.Ordinal),result.ItemAssessment.Hypotheses.Keys.Order(StringComparer.Ordinal));
        Assert.Equal(tcp,result.ItemAssessment.Hypotheses["H_tcp_open"]); Assert.Equal(kafka,result.ItemAssessment.Hypotheses["H_kafka_refused"]);
        Assert.Equal(security,result.SecurityFinding);
        if (input == "success_private") Assert.All(result.Repeats,row => Assert.Contains("v2_connection_path",row.Reasons));
    }

    private static ProbeV2Candidate Control(string item,string input)
    {
        bool error = input is "c0_error" or "c0_error_unconnected";
        var options = Options(item,"C0"); options.RunKind = "batch"; var evidence = ProbeV2Fixture.Evidence(options);
        if (error) Fail(evidence,"C0");
        if (input is "c0_unread" or "c0_wrong_value")
        {
            var read = evidence[("C0","read")];
            evidence[("C0","read")] = read with { Capture = read.Capture! with { Repeats = read.Capture.Repeats.Select(row => row with { ReadObservation = input == "c0_unread" ? new(0,0,null) :
                row.ReadObservation with { Record = row.ReadObservation.Record! with { ValueBase64 = "d3Jvbmc=" } } }).ToArray() } };
        }
        var attempt = Attempt("private",input == "c0_error_unconnected" ? "timed_out" : "connected");
        return Judge(options,evidence,ProbeV2Wire.Write(Record(options,evidence,[attempt]),65536));
    }

    private static ProbeV2Candidate Batch(string item,string configuration,bool success,ProbeV2ConnectionAttempt[]? attempts,
        Dictionary<string,ProbeV2Candidate>? previous = null)
    {
        var options = Options(item,configuration); options.RunKind = "batch"; var evidence = ProbeV2Fixture.Evidence(options);
        if (!success) Fail(evidence,configuration);
        return Judge(options,evidence,attempts is null ? null : ProbeV2Wire.Write(Record(options,evidence,attempts),65536),previous);
    }

    private static void AssertReason(string item,string configuration,string mutation,string? reason)
    {
        var options = Options(item,configuration); var evidence = ProbeV2Fixture.Evidence(options);
        bool fault = item == "A05" && configuration == "C1";
        if (fault && mutation != "five_delivered")
        {
            var sent = evidence[(configuration,"action")].Capture!.Repeats[0]; var received = evidence[(configuration,"read")].Capture!.Repeats[0];
            Fail(evidence,configuration);
            if (mutation == "one_delivered")
            {
                Replace(evidence,(configuration,"action"),row => row.Repeat == 1 ? sent : row);
                Replace(evidence,(configuration,"read"),row => row.Repeat == 1 ? received : row);
            }
        }
        string address = item == "A06" ? "public" : "private";
        var record = Record(options,evidence,[Attempt(address,fault ? "timed_out" : "connected")]);
        record = mutation switch
        {
            "pod_uid" => record with { PodUid = "another" },
            "port" => record with { Port = 9092 },
            "resolution_failed" => record with { Resolution = "failed", AddressCount = 0, Attempts = [] },
            "no_address" => record with { AddressCount = 0, Attempts = [] },
            "attempt_failed" => record with { Attempts = [Attempt(address,"failed")] },
            "public" => record with { Attempts = [Attempt("public","connected")] },
            "other" => record with { Attempts = [Attempt("other","connected")] },
            "timed_out" => record with { Attempts = [Attempt(address,"timed_out")] },
            "one_of_two_connected" => record with { AddressCount = 2, Attempts = [Attempt(address,"timed_out"),Attempt(address,"connected",2)] },
            "one_of_two_private" => record with { AddressCount = 2, Attempts = [Attempt("public","connected"),Attempt("private","connected",2)] },
            _ => record
        };
        byte[]? bytes = mutation == "missing" ? null : ProbeV2Wire.Write(record,65536);
        if (mutation == "oversized") bytes = Pad(bytes!,65537);
        if (mutation == "extra_key") bytes = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(bytes!)[..^1] + ",\"address\":\"10.0.0.1\"}");
        var candidate = Judge(options,evidence,bytes);
        Assert.All(candidate.Repeats,row =>
        {
            Assert.Equal(reason is null ? [] : [reason],row.Reasons.Where(x => x.StartsWith("v2_connection",StringComparison.Ordinal)));
            if (reason is not null) Assert.Equal("incomplete",row.Status);
        });
        // A final configuration has no published priors here, so the repeats carry the result.
        if (reason is null) Assert.All(candidate.Repeats,row => Assert.Equal("complete_valid",row.Status));
    }

    private static ProbeV2Options Options(string item,string configuration) => ProbeV2Fixture.Options(item,configuration);

    private static ProbeV2ConnectionAttempt Attempt(string address = "private",string outcome = "connected",int ordinal = 1) => new(ordinal,"ipv4",address,outcome,5);

    private static ProbeV2Connection Record(ProbeV2Options options,Dictionary<(string Configuration,string Stage),ProbeV2Evidence> evidence,ProbeV2ConnectionAttempt[] attempts)
    {
        var pod = evidence[(options.ConfigurationId,"action")].Pod!;
        var matrix = ProbeV2Matrix.For(options.ScenarioId,options.ConfigurationId,"action");
        return new(1,"probe_v2_connection",true,options.RunId,options.ScenarioId,options.ConfigurationId,"action",options.SourceCommit,
            pod.JobName,pod.PodName,pod.PodUid,pod.ServiceAccount,matrix.BootstrapPort,"resolved",attempts.Length,attempts);
    }

    private static ProbeV2Candidate Judge(ProbeV2Options options,Dictionary<(string Configuration,string Stage),ProbeV2Evidence> evidence,byte[]? connection,
        Dictionary<string,ProbeV2Candidate>? previous = null) => SingleActionConfigurationJudgement.V2Candidate(options,evidence,ProbeV2Fixture.Check(options,evidence),
            ProbeV2Fixture.Scope(options),previous ?? new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal),connection: connection);

    // A send that fails: no delivery, so the read stage has no location to read.
    internal static void Fail(Dictionary<(string Configuration,string Stage),ProbeV2Evidence> evidence,string configuration)
    {
        Replace(evidence,(configuration,"action"),row => row with { Result = "error", Delivery = null, Error = new(-192,false,"local","synthetic",10,1) });
        Replace(evidence,(configuration,"read"),row => row with
        {
            Admission = "not_applicable_no_delivery", ClientId = null, Terminal = false, ElapsedMs = 0, TerminalUnixMs = null,
            Settings = new Dictionary<string,string>(StringComparer.Ordinal), OmittedKeys = [], Requested = null, Delivery = null,
            ReadObservation = new(0,0,null), Result = null, Error = null, ClientErrors = [], Statistics = [], Diagnostics = []
        });
    }

    private static void Replace(Dictionary<(string Configuration,string Stage),ProbeV2Evidence> evidence,(string Configuration,string Stage) key,Func<ProbeV2Repeat,ProbeV2Repeat> change)
    {
        var value = evidence[key]; evidence[key] = value with { Capture = value.Capture! with { Repeats = value.Capture.Repeats.Select(change).ToArray() } };
    }

    private static byte[] Pad(byte[] source,int length)
    {
        byte[] padded = new byte[length]; padded.AsSpan().Fill(32); source.CopyTo(padded,0); return padded;
    }
}
