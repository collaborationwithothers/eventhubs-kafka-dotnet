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
    [InlineData("C0","no_address","v2_connection")][InlineData("C0","unresolved_with_address","v2_connection")][InlineData("C0","attempt_failed","v2_connection")]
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
    [InlineData("ordinal")][InlineData("address_family")][InlineData("address_class")][InlineData("outcome")][InlineData("elapsed_ms")]
    public void Given_RecordWhoseSecondAttemptIsMalformed_When_Judged_Then_ItIsUnusable(string field)
    {
        var options = Options("A06","C1"); var evidence = ProbeV2Fixture.Evidence(options);
        var first = Attempt("public","connected"); var second = Attempt("public","connected",2);
        var changed = field switch
        {
            "ordinal" => second with { Ordinal = 3 }, "address_family" => second with { AddressFamily = "ipv5" },
            "address_class" => second with { AddressClass = "secret" }, "outcome" => second with { Outcome = "open" },
            _ => second with { ElapsedMs = -1 }
        };
        var candidate = Judge(options,evidence,ProbeV2Wire.Write(Record(options,evidence,[first,changed]),65536));
        Assert.All(candidate.Repeats,row => Assert.Contains("v2_connection",row.Reasons));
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
    [InlineData("c0_error_read_back","untestable","failed_control","undecided")]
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

    [Theory]
    [InlineData("A05","C1","delivered_after_error")][InlineData("A05","C1","success_without_delivery")][InlineData("A05","C1","read_only")]
    [InlineData("A06","C1","delivered_after_error")][InlineData("A06","C1","success_without_delivery")][InlineData("A06","C1","read_only")]
    [InlineData("A05","C1","two_of_five")][InlineData("A06","C1","two_of_five")]
    public void Given_OneSignThatASendGotThrough_When_Judged_Then_ItCounts(string item,string configuration,string sign)
    {
        var options = Options(item,configuration); var evidence = ProbeV2Fixture.Evidence(options);
        var originals = evidence[(configuration,"action")].Capture!.Repeats;
        var sent = originals[0]; var received = evidence[(configuration,"read")].Capture!.Repeats[0];
        Fail(evidence,configuration);
        // Each repeat gets its own delivery back. The assertions look only at the finding and the path reason:
        // a repeat built this way can also fail other checks, such as the read admission.
        if (sign == "delivered_after_error") Replace(evidence,(configuration,"action"),row => row with { Delivery = originals[row.Repeat - 1].Delivery });
        if (sign == "success_without_delivery") Replace(evidence,(configuration,"action"),row => row with { Result = "success", Error = null });
        if (sign == "read_only") Replace(evidence,(configuration,"read"),row => received with { Repeat = row.Repeat });
        if (sign == "two_of_five") Replace(evidence,(configuration,"action"),row => row.Repeat is 2 or 4 ? originals[row.Repeat - 1] : row);
        var attempt = Attempt(item == "A06" ? "public" : "private",item == "A06" ? "connected" : "timed_out");
        var candidate = Judge(options,evidence,ProbeV2Wire.Write(Record(options,evidence,[attempt]),65536));
        Assert.Equal(item == "A06",candidate.SecurityFinding);
        Assert.All(candidate.Repeats,row => Assert.Equal(item == "A05",row.Reasons.Contains("v2_connection_path",StringComparer.Ordinal)));
    }

    [Theory]
    [InlineData("v2_identity")][InlineData("v2_configuration")][InlineData("v2_wire")]
    public void Given_A06SendWithoutFaithfulEvidence_When_Judged_Then_NoSecurityFindingIsRaised(string reason)
    {
        var options = Options("A06","C1"); var evidence = ProbeV2Fixture.Evidence(options);
        var action = evidence[("C1","action")];
        if (reason == "v2_identity") evidence[("C1","action")] = action with { Registration = action.Registration! with { SourceCommit = new string('2',40) } };
        if (reason == "v2_configuration") Replace(evidence,("C1","action"),row => row with { Requested = row.Requested! with { Topic = "document-state" } });
        if (reason == "v2_wire") Replace(evidence,("C1","action"),row => row with { Requested = row.Requested! with { Partition = -1 } });
        var candidate = Judge(options,evidence,ProbeV2Wire.Write(Record(options,evidence,[Attempt("public","connected")]),65536));
        Assert.All(candidate.Repeats,row => Assert.Contains(reason,row.Reasons));
        Assert.False(candidate.SecurityFinding);
    }

    [Theory]
    [InlineData("A05","same",true)][InlineData("A05","delivered_partition",false)][InlineData("A05","consumed_partition",false)]
    [InlineData("A05","value_kind",false)][InlineData("A05","value_match",false)]
    [InlineData("A06","same",true)][InlineData("A06","delivered_partition",false)][InlineData("A06","consumed_partition",false)]
    [InlineData("A06","value_kind",false)][InlineData("A06","value_match",false)]
    public void Given_TwoSuccessfulNetworkRepeats_When_Compared_Then_EveryObservedFieldMustMatch(string item,string field,bool equal)
    {
        var options = Options(item,"C0"); var evidence = ProbeV2Fixture.Evidence(options);
        var first = Judge(options,evidence,null).Repeats[0];
        var semantic = field switch
        {
            "delivered_partition" => first.SemanticOutcome with { DeliveredPartition = 1 },
            "consumed_partition" => first.SemanticOutcome with { ConsumedPartition = 1 },
            "value_kind" => first.SemanticOutcome with { ValueKind = "empty" },
            "value_match" => first.SemanticOutcome with { ValueMatch = false },
            _ => first.SemanticOutcome
        };
        Assert.Equal(equal,SingleActionConfigurationJudgement.V2Equal(item,"C0",first,first with { SemanticOutcome = semantic }));
    }

    [Theory]
    [InlineData("A05","C0",true)][InlineData("A05","C2",true)][InlineData("A05","C3",false)]
    [InlineData("A06","C0",true)][InlineData("A06","C1",true)][InlineData("A06","C2",false)]
    public void Given_ConfigurationNumber_When_MatrixIsRead_Then_OnlyTheDeclaredRowsExist(string item,string configuration,bool declared)
    {
        if (declared) Assert.Equal("produce_one",ProbeV2Matrix.For(item,configuration,"action").Action);
        else Assert.Equal("v2_configuration",Assert.Throws<InvalidOperationException>(() => ProbeV2Matrix.For(item,configuration,"action")).Message);
    }

    [Theory]
    [InlineData("A05","C0",9093,"private")][InlineData("A05","C1",9093,"blocked")][InlineData("A05","C2",9092,"private")]
    [InlineData("A06","C0",9093,"private")][InlineData("A06","C1",9093,"public_address")]
    public void Given_NetworkRow_When_MatrixIsRead_Then_ItHoldsTheApprovedValues(string item,string configuration,int port,string path)
    {
        var row = ProbeV2Matrix.For(item,configuration,"action");
        Assert.Equal(("produce_one","loadgen","document-events","explicit",(int?)0,"marker","item_unique",330000,port,path),
            (row.Action,row.Account,row.Topic,row.PartitionMode,row.Partition,row.ValueKind,row.KeyRule,row.WindowMs,row.BootstrapPort,row.NetworkPath));
    }

    // Only the A06 action client sets reconnect.backoff.ms, so no other stage may be expected to.
    [Theory]
    [InlineData("A05","C0","action",null)][InlineData("A05","C0","read",null)]
    [InlineData("A05","C1","action",null)][InlineData("A05","C1","read",null)]
    [InlineData("A05","C2","action",null)][InlineData("A05","C2","read",null)]
    [InlineData("A06","C0","action",2000)][InlineData("A06","C0","read",null)]
    [InlineData("A06","C1","action",2000)][InlineData("A06","C1","read",null)]
    public void Given_NetworkStage_When_MatrixIsRead_Then_OnlyA06ActionHasReconnectBackoff(string item,string configuration,string stage,int? backoff) =>
        Assert.Equal(backoff,ProbeV2Matrix.For(item,configuration,stage).ReconnectBackoffMs);

    [Theory]
    [InlineData("A05","C2","connected")][InlineData("A05","C2","timed_out")]
    [InlineData("A06","C1","refused")][InlineData("A06","C1","timed_out")]
    public void Given_FinalNetworkAssessment_When_Published_Then_ItsShapeIsAccepted(string item,string configuration,string outcome)
    {
        var previous = new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal) { ["C0"] = Control(item,outcome) };
        if (item == "A05") previous["C1"] = Batch("A05","C1",false,[Attempt("private","timed_out")]);
        var candidate = Batch(item,configuration,false,[Attempt(item == "A06" ? "public" : "private",outcome)],previous);
        Assert.NotNull(candidate.ItemAssessment!.Verdict);
        var options = Options(item,configuration); options.RunKind = "batch";
        byte[] bytes = ProbeV2Wire.Write(candidate,16777216);
        string prefix = ProbeV2Matrix.Prefix(options.RunId,item,configuration), job = ProbeV2Matrix.Job(options.RunId,item,configuration,"judge");
        var receipt = new ProbeV2JudgeReceipt(2,"single-action-v2-judge",options.RunId,item,configuration,options.SourceCommit,job,job + "-abc","uid",
            prefix + "candidate.json",Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(bytes)),0,true);
        Assert.True(SingleActionConfigurationJudgement.V2Published(options,configuration,candidate,receipt,bytes));
    }

    [Fact]
    public void Given_A06ControlSendOverAPublicAddress_When_Judged_Then_NoSecurityFindingIsRaised()
    {
        var options = Options("A06","C0"); var evidence = ProbeV2Fixture.Evidence(options);
        var candidate = Judge(options,evidence,ProbeV2Wire.Write(Record(options,evidence,[Attempt("public","connected")]),65536));
        Assert.False(candidate.SecurityFinding);
        Assert.All(candidate.Repeats,row => Assert.Contains("v2_connection_path",row.Reasons));
    }

    private static ProbeV2Candidate Control(string item,string input)
    {
        bool error = input is "c0_error" or "c0_error_unconnected";
        var options = Options(item,"C0"); options.RunKind = "batch"; var evidence = ProbeV2Fixture.Evidence(options);
        if (error) Fail(evidence,"C0");
        // A fatal error comes first and the delivery still follows, so the send is an error whose value is read back.
        var fatal = new ProbeV2Error(-150,true,"local","synthetic",10,0);
        if (input == "c0_error_read_back") Replace(evidence,("C0","action"),row => row with { Result = "error", Error = fatal, ClientErrors = [fatal] });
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
            "unresolved_with_address" => record with { Resolution = "failed" },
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
