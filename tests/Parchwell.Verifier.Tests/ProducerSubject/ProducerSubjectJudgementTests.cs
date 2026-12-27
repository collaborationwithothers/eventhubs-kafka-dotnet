using System.Text;
using System.Text.Json.Nodes;
using Parchwell.Verifier.VerifyRun.ProducerSubject;
using Xunit;
using static Parchwell.Verifier.Tests.ProducerSubject.ProducerSubjectFixture;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.ProducerSubject;

/// <summary>
/// The rules that decide whether a producer-subject repeat counts and which ending it has (ADR-024). Each invalid case
/// changes one thing in a valid repeat, so the reason it gives can come only from that change.
/// </summary>
public sealed class ProducerSubjectJudgementTests
{
    private static ProducerSubjectRepeat Judge(JournalBuilder journal, ProducerSubjectPodEvidence? pod = null, string phase = "C1",
        Action<JsonObject>? manifest = null, Action<JsonObject>? completion = null, ProducerSubjectExpectation? expected = null, IReadOnlyDictionary<string, string>? settings = null) =>
        Judge(Publish(journal.Build(), phase: phase, manifest: manifest, completion: completion), pod ?? Pod(phase: phase), expected ?? Expected(phase), settings);

    private static ProducerSubjectRepeat Judge(ProducerSubjectPublication publication, ProducerSubjectPodEvidence? pod = null,
        ProducerSubjectExpectation? expected = null, IReadOnlyDictionary<string, string>? settings = null) =>
        ProducerSubjectJudgement.JudgeRepeat(pod ?? Pod(), publication, expected ?? Expected(), settings ?? Settings, Limits).Result;

    private static void AssertInvalid(ProducerSubjectRepeat repeat, params string[] reasons)
    {
        Assert.Equal(reasons, repeat.Reasons);
        Assert.Equal("invalid", repeat.Status);
        Assert.Null(repeat.Ending);
        Assert.Null(repeat.Registration);
        Assert.Null(repeat.Produce);
        Assert.Null(repeat.Memory);
        Assert.Null(repeat.ClientErrors);
        Assert.Null(repeat.BrokerCount);
    }

    private static void AssertValid(ProducerSubjectRepeat repeat, string ending)
    {
        Assert.Empty(repeat.Reasons);
        Assert.Equal("complete_valid", repeat.Status);
        Assert.Equal(ending, repeat.Ending);
    }

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_WholeEvidence_When_Judged_Then_RepeatIsCompleteValid(string phase) =>
        AssertValid(Judge(JournalBuilder.Started(phase: phase), phase: phase), "oom_before_queuefull");

    // V1. Nothing else is said about a repeat that did not run, even when other evidence is bad.
    [Fact]
    public void Given_RepeatNotObserved_When_Judged_Then_ItIsIncompleteWithThatReasonOnly()
    {
        var repeat = Judge(new ProducerSubjectPublication(null, null, null), NotObserved(3));
        Assert.Equal((3, "incomplete"), (repeat.Repeat, repeat.Status));
        Assert.Equal(["repeat_not_observed"], repeat.Reasons);
        Assert.Null(repeat.Ending);
        Assert.Null(repeat.Produce);
    }

    // V2. A missing object leaves the checks that need it out and the others in.
    [Fact]
    public void Given_AnObjectMissing_When_Judged_Then_PublicationIsIncomplete()
    {
        ProducerSubjectPublication whole = Publish(JournalBuilder.Started().Build());
        AssertInvalid(Judge(whole with { Manifest = null }), "publication_incomplete");
        AssertInvalid(Judge(whole with { Completion = null }), "publication_incomplete");
        AssertInvalid(Judge(whole with { Journal = null }), "publication_incomplete");
        AssertInvalid(Judge(new ProducerSubjectPublication(null, null, null)), "publication_incomplete");
    }

    [Theory]
    [InlineData("{")]
    [InlineData("[]")]
    [InlineData("{}")]
    [InlineData("\u0001")]
    public void Given_MalformedControlObject_When_Judged_Then_PublicationIsIncomplete(string content)
    {
        ProducerSubjectPublication whole = Publish(JournalBuilder.Started().Build());
        AssertInvalid(Judge(whole with { Manifest = Encoding.UTF8.GetBytes(content) }), "publication_incomplete");
        AssertInvalid(Judge(whole with { Completion = Encoding.UTF8.GetBytes(content) }), "publication_incomplete");
        AssertInvalid(Judge(whole with { Completion = [0xff] }), "publication_incomplete");
    }

    [Fact]
    public void Given_ControlObjectWithAnExtraKey_When_Judged_Then_PublicationIsIncomplete()
    {
        AssertInvalid(Judge(JournalBuilder.Started(), manifest: value => value["extra"] = 1), "publication_incomplete");
        AssertInvalid(Judge(JournalBuilder.Started(), completion: value => value["extra"] = 1), "publication_incomplete");
    }

    [Theory]
    [InlineData(65536, true)]
    [InlineData(65537, false)]
    public void Given_ControlObjectAtItsLimit_When_Judged_Then_OnlyALongerOneIsRefused(int length, bool valid)
    {
        ProducerSubjectPublication whole = Publish(JournalBuilder.Started().Build());
        var repeat = Judge(whole with { Completion = [.. whole.Completion!, .. Enumerable.Repeat((byte)' ', length - whole.Completion!.Length)] });
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "publication_incomplete");
    }

    // The padding is one torn record, which a kill may leave, so the length is the only thing the two cases differ in.
    [Theory]
    [InlineData(67108864, true)]
    [InlineData(67108865, false)]
    public void Given_JournalAtItsLimit_When_Judged_Then_OnlyALongerOneIsRefused(int length, bool valid)
    {
        byte[] journal = new byte[length];
        JournalBuilder.Started().Build().CopyTo(journal, 0);
        var repeat = Judge(Publish(journal));
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "publication_incomplete");
    }

    [Theory]
    [InlineData("journal_status", "missing")]
    [InlineData("journal_status", "too_large")]
    [InlineData("producer_process", "running")]
    [InlineData("journal_sha256", "0000000000000000000000000000000000000000000000000000000000000000")]
    [InlineData("journal_sha256", null)]
    [InlineData("journal_bytes", null)]
    public void Given_ManifestThatDoesNotDescribeTheJournal_When_Judged_Then_PublicationIsIncomplete(string key, string? value) =>
        AssertInvalid(Judge(JournalBuilder.Started(), manifest: manifest => manifest[key] = value), "publication_incomplete");

    [Theory]
    [InlineData(-1)]
    [InlineData(1)]
    public void Given_JournalLengthOffByOne_When_Judged_Then_PublicationIsIncomplete(int difference) =>
        AssertInvalid(Judge(JournalBuilder.Started(), manifest: manifest => manifest["journal_bytes"] = (int)manifest["journal_bytes"]! + difference), "publication_incomplete");

    [Fact]
    public void Given_ReceiptThatNamesAnotherManifest_When_Judged_Then_PublicationIsIncomplete() =>
        AssertInvalid(Judge(JournalBuilder.Started(), completion: receipt => receipt["manifest_sha256"] = new string('0', 64)), "publication_incomplete");

    [Fact]
    public void Given_ProducerNotObservedByThePublisher_When_Judged_Then_TheDocumentedValueIsAccepted() =>
        AssertValid(Judge(JournalBuilder.Started(), manifest: manifest => manifest["producer_process"] = "not_observed"), "oom_before_queuefull");

    public static TheoryData<string> IdentityKeys => new(Identity().Select(pair => pair.Key));

    // Evidence of another run, phase, repeat or pod must never be counted for this one.
    [Theory, MemberData(nameof(IdentityKeys))]
    public void Given_AnIdentityKeyOfAnotherRepeat_When_Judged_Then_TheObjectThatHoldsItIsRefused(string key)
    {
        JsonNode? Other(JsonNode? value) => value!.GetValueKind() == System.Text.Json.JsonValueKind.Number ? 2 : "other";
        AssertInvalid(Judge(JournalBuilder.Started(), manifest: value => value[key] = Other(value[key])), "publication_incomplete");
        AssertInvalid(Judge(JournalBuilder.Started(), completion: value => value[key] = Other(value[key])), "publication_incomplete");
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0][key] = Other(journal.Records[0][key]);
        // A record with another schema version is no registration at all, so its configuration is not compared either.
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    [Fact]
    public void Given_AnotherInstanceIdInTheRegistration_When_Judged_Then_JournalIsInvalid()
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0]["instance_id"] = "other";
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    [Fact]
    public void Given_PodWithoutAUid_When_Judged_Then_NeitherObjectMatchesIt() =>
        AssertInvalid(Judge(JournalBuilder.Started(), Pod() with { PodUid = null }), "publication_incomplete", "journal_invalid");

    // V3.
    [Fact]
    public void Given_EmptyJournal_When_Judged_Then_JournalIsInvalid() =>
        AssertInvalid(Judge(new JournalBuilder()), "journal_invalid", "warmup_not_delivered");

    [Fact]
    public void Given_RegistrationThatIsNotFirst_When_Judged_Then_JournalIsInvalid()
    {
        JournalBuilder journal = JournalBuilder.Started();
        JsonObject terminal = journal.Find("terminal");
        journal.Records.Remove(terminal);
        journal.Records.Insert(0, terminal);
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    [Fact]
    public void Given_NoWindowStart_When_Judged_Then_JournalIsInvalid() =>
        AssertInvalid(Judge(new JournalBuilder().Register().Prepared(-1).Accepted(-1).Terminal(-1)), "journal_invalid");

    [Fact]
    public void Given_ARecordAfterProducerEnd_When_Judged_Then_JournalIsInvalid()
    {
        AssertValid(Judge(JournalBuilder.Started().Add("window_end").Add("producer_end")), "oom_before_queuefull");
        AssertInvalid(Judge(JournalBuilder.Started().Add("producer_end").Memory()), "journal_invalid");
        JournalBuilder torn = JournalBuilder.Started().Add("producer_end");
        torn.Torn = "{";
        AssertInvalid(Judge(torn), "journal_invalid");
    }

    // The kernel can stop the producer in the middle of a write. Nothing else may cut a record short.
    [Theory]
    [InlineData("OOMKilled", 137, true)]
    [InlineData("Completed", 70, false)]
    public void Given_TornLastRecord_When_Judged_Then_OnlyAKillExcusesIt(string reason, int exitCode, bool valid)
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Torn = "{\"schema_version\":1,\"kind\":\"prep";
        var repeat = Judge(journal, Pod(reason: reason, exitCode: exitCode));
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "journal_invalid");
    }

    [Theory]
    [InlineData("main", 2)]
    [InlineData("sampler", 1)]
    [InlineData("sampler", 2)]
    [InlineData("delivery", 1)]
    public void Given_AWriterThatSkipsANumber_When_Judged_Then_JournalIsInvalid(string writer, int position)
    {
        JournalBuilder journal = JournalBuilder.Started().Memory().Memory();
        AssertValid(Judge(journal), "oom_before_queuefull");
        foreach (JsonObject record in journal.Records.Where(record => (string?)record["writer"] == writer).Skip(position - 1))
            record["sequence"] = (long)record["sequence"]! + 1;
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    [Fact]
    public void Given_ARepeatedSequenceNumber_When_Judged_Then_JournalIsInvalid()
    {
        JournalBuilder journal = JournalBuilder.Started().Memory().Memory();
        journal.Records[^1]["sequence"] = 1;
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    private static JournalBuilder EveryKind() => JournalBuilder.Started().Prepared(0).Accepted(0).Prepared(1).Rejected(1, "Local_Fail").Terminal(0, "Local_PurgeQueue")
        .Memory().Statistics().ClientError("Local_Transport").Add("window_end").Add("managed_out_of_memory");

    // Each kind has its own closed set of keys, in the documented order. `warmup_failed` cannot stand beside a window.
    [Fact]
    public void Given_EveryRecordKind_When_AKeyIsLostOrAddedOrMoved_Then_JournalIsInvalid()
    {
        AssertValid(Judge(EveryKind()), "oom_before_queuefull");
        AssertValid(Judge(EveryKind().Add("warmup_failed")), "oom_before_queuefull");
        for (int index = 1; index < EveryKind().Records.Count; index++)
        {
            foreach (string key in EveryKind().Records[index].Select(pair => pair.Key))
            {
                JournalBuilder journal = EveryKind();
                JsonNode? value = journal.Records[index][key]?.DeepClone();
                journal.Records[index].Remove(key);
                Assert.Contains("journal_invalid", Judge(journal).Reasons);
                journal.Records[index][key] = value;
                bool last = EveryKind().Records[index].Last().Key == key;
                Assert.Equal(!last, Judge(journal).Reasons.Contains("journal_invalid"));
            }
            JournalBuilder extra = EveryKind();
            extra.Records[index]["extra"] = 1;
            Assert.Contains("journal_invalid", Judge(extra).Reasons);
        }
    }

    [Theory]
    [InlineData("prepared", "index", "\"0\"")]
    [InlineData("prepared", "index", "1.5")]
    [InlineData("prepared", "partition", "null")]
    [InlineData("accepted", "index", "null")]
    [InlineData("synchronous_rejection", "index", "null")]
    [InlineData("synchronous_rejection", "error_code", "1")]
    [InlineData("terminal", "index", "null")]
    [InlineData("terminal", "error_code", "null")]
    [InlineData("terminal", "persistence_status", "1")]
    [InlineData("memory", "msg_cnt", "\"1\"")]
    [InlineData("memory", "memory_current", "1.5")]
    [InlineData("statistics", "report", "[]")]
    [InlineData("statistics", "report", "null")]
    [InlineData("client_error", "error_code", "7")]
    [InlineData("client_error", "is_fatal", "0")]
    [InlineData("window_end", "schema_version", "2")]
    [InlineData("window_end", "kind", "\"window_stop\"")]
    [InlineData("window_end", "kind", "1")]
    [InlineData("window_end", "writer", "\"sampler\"")]
    [InlineData("window_end", "sequence", "\"6\"")]
    [InlineData("window_end", "written_utc", "\"2026-01-01T00:00:00Z\"")]
    [InlineData("window_end", "written_utc", "1")]
    [InlineData("managed_out_of_memory", "sequence", "2")]
    public void Given_AValueOfAnotherType_When_Judged_Then_JournalIsInvalid(string kind, string key, string json)
    {
        JournalBuilder journal = EveryKind();
        journal.Find(kind)[key] = JsonNode.Parse(json);
        Assert.Contains("journal_invalid", Judge(journal).Reasons);
    }

    [Theory]
    [InlineData("topic", "1")]
    [InlineData("stall_mode", "null")]
    [InlineData("configured_memory_limit_mib", "\"512\"")]
    [InlineData("cgroup_v2", "1")]
    [InlineData("memory_max", "\"max\"")]
    [InlineData("cpu_max", "1")]
    [InlineData("server_gc", "null")]
    [InlineData("gc_total_available_memory_bytes", "null")]
    [InlineData("managed_version", "null")]
    [InlineData("native_version", "2")]
    [InlineData("gc_environment", "[]")]
    [InlineData("gc_environment", "{\"DOTNET_gcServer\":1}")]
    [InlineData("effective_settings", "null")]
    [InlineData("effective_settings", "{\"client.id\":1}")]
    public void Given_ARegistrationValueOfAnotherType_When_Judged_Then_JournalIsInvalid(string key, string json)
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0][key] = JsonNode.Parse(json);
        AssertInvalid(Judge(journal), "journal_invalid");
    }

    [Fact]
    public void Given_ASettingNamedTwice_When_Judged_Then_JournalIsInvalid()
    {
        string journal = Encoding.UTF8.GetString(JournalBuilder.Started().Build()).Replace("\"client.id\":\"synthetic\"", "\"client.id\":\"synthetic\",\"client.id\":\"synthetic\"", StringComparison.Ordinal);
        AssertInvalid(Judge(Publish(Encoding.UTF8.GetBytes(journal))), "journal_invalid");
    }

    [Theory]
    [InlineData("\n")]
    [InlineData("[]\n")]
    [InlineData("{}\n")]
    [InlineData("{\"kind\":\"memory\"\n")]
    [InlineData("{\"kind\":\"\\ud800\"}\n")]
    public void Given_ALineThatIsNoRecord_When_Judged_Then_JournalIsInvalid(string line) =>
        AssertInvalid(Judge(Publish([.. JournalBuilder.Started().Build(), .. Encoding.UTF8.GetBytes(line)])), "journal_invalid");

    [Fact]
    public void Given_ALineThatIsNotUtf8_When_Judged_Then_JournalIsInvalid()
    {
        byte[] journal = JournalBuilder.Started().ClientError("x").Build();
        journal[Array.LastIndexOf(journal, (byte)'x')] = 0xff;
        AssertInvalid(Judge(Publish(journal)), "journal_invalid");
    }

    [Fact]
    public void Given_ByteThatIsNotUtf8InAValueNoCheckUses_When_Judged_Then_JournalIsInvalid()
    {
        byte[] content = JournalBuilder.Started().Build();
        AssertValid(Judge(Publish(content)), "oom_before_queuefull");
        content[content.AsSpan().IndexOf("Persisted"u8)] = 0xFF;
        Assert.Contains("journal_invalid", Judge(Publish(content)).Reasons);
    }

    [Fact]
    public void Given_ASecondOutOfMemoryRecord_When_Judged_Then_JournalIsInvalid()
    {
        AssertValid(Judge(JournalBuilder.Started().Add("managed_out_of_memory")), "oom_before_queuefull");
        Assert.Contains("journal_invalid", Judge(JournalBuilder.Started().Add("managed_out_of_memory").Add("managed_out_of_memory")).Reasons);
    }

    // The producer's own limit counts the newline.
    [Theory]
    [InlineData(262144, true)]
    [InlineData(262145, false)]
    public void Given_ARecordAtItsLimit_When_Judged_Then_OnlyALongerOneIsRefused(int length, bool valid)
    {
        JournalBuilder journal = JournalBuilder.Started().ClientError("");
        journal.Records[^1]["error_code"] = new string('x', length - 1 - journal.Records[^1].ToJsonString().Length);
        var repeat = Judge(journal);
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "journal_invalid");
    }

    // V4. One delivered message of the load shows that the stall did not hold.
    [Fact]
    public void Given_ADeliveryAtTheSameTimestampAsWindowStart_When_Judged_Then_ItIsLate() =>
        AssertInvalid(Judge(JournalBuilder.Started().Prepared(0).Accepted(0).Terminal(0)), "late_delivery");

    [Fact]
    public void Given_ADeliveryPreparedAfterWindowStart_When_Judged_Then_ItIsLate() =>
        AssertInvalid(Judge(JournalBuilder.Started().Prepared(0, 5).Accepted(0, 5).Terminal(0, "NoError", 6)), "late_delivery");

    [Fact]
    public void Given_AFailedMessageOfTheLoad_When_Judged_Then_ItIsNotADelivery() =>
        AssertValid(Judge(JournalBuilder.Started().Prepared(0, 5).Accepted(0, 5).Terminal(0, "Local_MsgTimedOut", 6)), "oom_before_queuefull");

    [Theory]
    [InlineData(1000, false)]
    [InlineData(1000.0001, true)]
    public void Given_ALateLimitAboveZero_When_Judged_Then_TheTimeAfterWindowStartDecides(double preparedMs, bool late)
    {
        var repeat = Judge(JournalBuilder.Started().Prepared(0, preparedMs).Accepted(0, preparedMs).Terminal(0, "NoError", 2000), expected: Expected() with { LateDeliveryMs = 1000 });
        if (late) AssertInvalid(repeat, "late_delivery");
        else AssertValid(repeat, "oom_before_queuefull");
    }

    [Fact]
    public void Given_ALoadMessagePreparedBeforeWindowStart_When_Judged_Then_ItsDeliveryIsNotLate() =>
        AssertValid(Judge(new JournalBuilder().Register().Prepared(-1, -9).Accepted(-1, -9).Terminal(-1, "NoError", -8).Prepared(0, 0).Terminal(0).Add("window_start")), "oom_before_queuefull");

    // The warm-up is meant to be delivered, so the order rule leaves it out.
    [Fact]
    public void Given_AWarmupPreparedAfterWindowStartAtTheSameTime_When_Judged_Then_ItsDeliveryIsNotLate() =>
        AssertValid(Judge(new JournalBuilder().Register().Add("window_start").Prepared(-1).Accepted(-1).Terminal(-1)), "oom_before_queuefull");

    // V5.
    [Theory]
    [InlineData(0, 0, true)]
    [InlineData(2, 2, true)]
    [InlineData(2, 1, true)]
    [InlineData(0, 1, false)]
    [InlineData(null, 0, false)]
    [InlineData(0, null, false)]
    public void Given_PublisherOomKillCounts_When_Judged_Then_ARiseOrAnUnreadCountIsInvalid(int? before, int? after, bool valid)
    {
        var repeat = Judge(JournalBuilder.Started(), manifest: manifest => { manifest["oom_kill_before"] = before; manifest["oom_kill_after"] = after; });
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "publisher_oom_kill");
    }

    [Theory]
    [InlineData("oom_kill_before")]
    [InlineData("oom_kill_after")]
    public void Given_AnOomKillCountOfAnotherType_When_Judged_Then_TheManifestIsMalformedToo(string key) =>
        AssertInvalid(Judge(JournalBuilder.Started(), manifest: manifest => manifest[key] = "0"), "publication_incomplete", "publisher_oom_kill");

    // V6.
    [Theory]
    [InlineData("Completed", 0)]
    [InlineData("Error", 1)]
    [InlineData("Error", 3)]
    [InlineData("Error", 137)]
    [InlineData("Error", 69)]
    [InlineData("Error", 71)]
    [InlineData(null, null)]
    public void Given_AnEndThatAdr024DoesNotName_When_Judged_Then_ItIsUnrecognised(string? reason, int? exitCode) =>
        AssertInvalid(Judge(JournalBuilder.Started(), Pod(reason: reason, exitCode: exitCode)), "producer_end_unrecognised");

    [Fact]
    public void Given_AFailedExitAfterProducerEnd_When_Judged_Then_ItIsUnrecognised() =>
        AssertInvalid(Judge(JournalBuilder.Started().Add("producer_end"), Pod(reason: "Error", exitCode: 1)), "producer_end_unrecognised");

    [Theory]
    [InlineData(0, new[] { "publication_incomplete" })]
    [InlineData(1, new[] { "publication_incomplete", "producer_end_unrecognised" })]
    public void Given_NoJournal_When_Judged_Then_OnlyAnExitCodeThatNeedsNoJournalIsUnrecognised(int exitCode, string[] reasons) =>
        AssertInvalid(Judge(Publish(JournalBuilder.Started().Build()) with { Journal = null }, Pod(reason: "x", exitCode: exitCode)), reasons);

    // V7.
    [Theory]
    [InlineData("Evicted", false)]
    [InlineData("Failed", true)]
    public void Given_APodReason_When_Judged_Then_OnlyEvictionIsInvalid(string reason, bool valid)
    {
        var repeat = Judge(JournalBuilder.Started(), Pod() with { PodReason = reason });
        if (valid) AssertValid(repeat, "oom_before_queuefull");
        else AssertInvalid(repeat, "pod_evicted");
    }

    // V8. Without a delivered warm-up, nothing shows that the producer could reach the broker before the stall.
    [Fact]
    public void Given_NoDeliveredWarmup_When_Judged_Then_RepeatIsInvalid()
    {
        AssertInvalid(Judge(new JournalBuilder().Register().Prepared(-1).Accepted(-1).Add("window_start")), "warmup_not_delivered");
        AssertInvalid(Judge(new JournalBuilder().Register().Prepared(-1).Accepted(-1).Terminal(-1, "Local_MsgTimedOut").Add("window_start")), "warmup_not_delivered");
        AssertInvalid(Judge(new JournalBuilder().Register().Prepared(0).Accepted(0).Terminal(0).Add("window_start")), "warmup_not_delivered");
    }

    // V9.
    [Theory]
    [InlineData(false, true)]
    [InlineData(true, false)]
    [InlineData(false, false)]
    public void Given_APolicyThatWasNotConfirmedOrNotDeleted_When_Judged_Then_RepeatIsInvalid(bool confirmed, bool deleted) =>
        AssertInvalid(Judge(JournalBuilder.Started(), Pod() with { PolicyConfirmed = confirmed, PolicyDeleted = deleted }), "policy_unconfirmed");

    [Theory]
    [InlineData(true)]
    [InlineData(null)]
    public void Given_ALateOrUnknownPolicy_When_Judged_Then_ItIsOnlyRecorded(bool? late)
    {
        var repeat = Judge(JournalBuilder.Started(), Pod() with { PolicyLate = late });
        AssertValid(repeat, "oom_before_queuefull");
        Assert.Equal(late, repeat.Pod.PolicyLate);
    }

    // V10. The producer must have run at the limit and with the settings the scenario declares.
    [Theory]
    [InlineData("memory_max", "536870911")]
    [InlineData("memory_max", "536870913")]
    [InlineData("memory_max", "4294967296")]
    [InlineData("memory_max", "null")]
    [InlineData("configured_memory_limit_mib", "511")]
    [InlineData("stall_mode", "\"from_start\"")]
    [InlineData("topic", "\"document-events\"")]
    [InlineData("gc_environment", "{\"DOTNET_gcServer\":\"1\"}")]
    [InlineData("effective_settings", "{\"client.id\":\"synthetic\",\"queue.buffering.max.kbytes\":\"1048575\"}")]
    [InlineData("effective_settings", "{\"client.id\":\"synthetic\"}")]
    [InlineData("effective_settings", "{\"client.id\":\"synthetic\",\"queue.buffering.max.kbytes\":\"1048576\",\"linger.ms\":\"5\"}")]
    [InlineData("effective_settings", "{\"client.id\":\"synthetic\",\"linger.ms\":\"5\"}")]
    public void Given_AConfigurationThatIsNotTheScenarios_When_Judged_Then_ItIsAMismatch(string key, string json)
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0][key] = JsonNode.Parse(json);
        AssertInvalid(Judge(journal), "configuration_mismatch");
    }

    [Fact]
    public void Given_AnAuthenticationSettingOnOneSideOnly_When_Judged_Then_ItIsNotCompared()
    {
        var withAuthentication = new Dictionary<string, string>(Settings, StringComparer.Ordinal) { ["sasl.mechanism"] = "OAUTHBEARER" };
        AssertValid(Judge(JournalBuilder.Started(), settings: withAuthentication), "oom_before_queuefull");
        AssertValid(Judge(JournalBuilder.Started(settings: withAuthentication)), "oom_before_queuefull");
    }

    // Every reason is listed, in the contract's order, so one fault cannot hide another.
    [Fact]
    public void Given_EveryFaultAtOnce_When_Judged_Then_AllReasonsAreListedInOrder()
    {
        JournalBuilder journal = new JournalBuilder().Register().Add("window_start").Prepared(0).Accepted(0).Terminal(0).Add("producer_end").Memory();
        journal.Records[0]["topic"] = "document-events";
        AssertInvalid(Judge(journal, Pod(reason: "Error", exitCode: 1) with { PodReason = "Evicted", PolicyDeleted = false },
                manifest: manifest => { manifest["journal_status"] = "missing"; manifest["oom_kill_after"] = 1; }),
            "publication_incomplete", "journal_invalid", "late_delivery", "publisher_oom_kill", "producer_end_unrecognised", "pod_evicted",
            "warmup_not_delivered", "policy_unconfirmed", "configuration_mismatch");
    }

    [Fact]
    public void Given_TwoFaults_When_Judged_Then_BothReasonsAreListedInOrder() =>
        AssertInvalid(Judge(JournalBuilder.Started().Prepared(0).Accepted(0).Terminal(0), Pod() with { PodReason = "Evicted" }), "late_delivery", "pod_evicted");

    // V11 cannot be reached through the other checks, so the closing step is tested on its own.
    [Fact]
    public void Given_NoReasonAndNoEnding_When_Closed_Then_ItFailsClosed() =>
        AssertInvalid(ProducerSubjectJudgement.Close(Pod(), [], ProducerSubjectJudgement.ReadJournal(JournalBuilder.Started().Build(), 262144), null).Result, "ending_missing");

    [Fact]
    public void Given_NoRecognisedEnd_When_EndingIsRead_Then_ThereIsNone() =>
        Assert.Null(ProducerSubjectJudgement.Ending(Pod(reason: "Error", exitCode: 1), ProducerSubjectJudgement.ReadJournal(JournalBuilder.Started().Build(), 262144), "K03-producer"));

    [Fact]
    public void Given_TheHeapLimitScenarioAndNoRecognisedEnd_When_EndingIsRead_Then_ThereIsNone() =>
        Assert.Null(ProducerSubjectJudgement.Ending(Pod(reason: "Error", exitCode: 1),
            ProducerSubjectJudgement.ReadJournal(JournalBuilder.Started().Rejected(0).Build(), 262144), "K03-heap-limit"));

    // The error Hari's question 5 is about: a client error describes the stall and never invalidates a repeat.
    [Fact]
    public void Given_AClientErrorAndACleanExit_When_Judged_Then_RepeatIsValidAndCountsIt()
    {
        var repeat = Judge(JournalBuilder.Started().ClientError("Local_Application").ClientError("Local_Transport").ClientError("Local_Transport").Add("producer_end"), Pod(reason: "Completed", exitCode: 0));
        AssertValid(repeat, "neither");
        Assert.Equal([new("Local_Application", 1), new("Local_Transport", 2)], repeat.ClientErrors!);
    }

    // The order is ADR-024's: a full queue counts even when the producer is killed for memory later.
    [Theory]
    [InlineData("Local_QueueFull", "OOMKilled", 137, "queuefull_before_oom")]
    [InlineData("Local_QueueFull", "Error", 70, "queuefull_before_oom")]
    [InlineData("Local_QueueFull", "Completed", 0, "queuefull_before_oom")]
    [InlineData("Local_MsgSizeTooLarge", "OOMKilled", 137, "oom_before_queuefull")]
    [InlineData("Local_MsgSizeTooLarge", "Error", 70, "managed_oom")]
    [InlineData("Local_MsgSizeTooLarge", "OOMKilled", 70, "oom_before_queuefull")]
    [InlineData("Local_MsgSizeTooLarge", "Completed", 0, "neither")]
    public void Given_ARejectionAndAnEnd_When_Judged_Then_TheFirstEndingThatHoldsIsGiven(string code, string reason, int exitCode, string ending)
    {
        JournalBuilder journal = JournalBuilder.Started().Prepared(0).Rejected(0, code);
        if (exitCode == 0) journal.Add("producer_end");
        AssertValid(Judge(journal, Pod(reason: reason, exitCode: exitCode)), ending);
    }

    [Fact]
    public void Given_AFailedTerminalWithTheQueueFullCode_When_Judged_Then_ItIsNotAFullQueue() =>
        AssertValid(Judge(JournalBuilder.Started().Prepared(0).Accepted(0).Terminal(0, "Local_QueueFull")), "oom_before_queuefull");

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Given_ExitCode70_When_Judged_Then_TheEndingNeedsNoJournalRecord(bool recorded)
    {
        JournalBuilder journal = JournalBuilder.Started();
        if (recorded) journal.Add("managed_out_of_memory");
        AssertValid(Judge(journal, Pod(reason: "Error", exitCode: 70)), "managed_oom");
    }

    // The counts of the smoke's trials 3 and 4, rebuilt as synthetic journals (plan of issue #982, section 6).
    [Fact]
    public void Given_AFullQueueAfter16384Messages_When_Judged_Then_TheCountsAreThoseOfTheJournal()
    {
        JournalBuilder journal = JournalBuilder.Started(phase: "C0");
        for (int index = 0; index < 24000; index++)
        {
            double at = index < 16384 ? index * 5 : 81921 + (index - 16384) * 5;
            journal.Prepared(index, at);
            if (index < 16384) journal.Accepted(index, at);
            else journal.Rejected(index, milliseconds: at);
        }
        var produce = Judge(journal, phase: "C0").Produce!;
        Assert.Equal((24000, 16384, 81921L, 16384, 119996L, 16384, 0),
            (produce.Prepared, produce.Accepted, produce.FirstQueueFullMs, produce.AcceptedBeforeQueueFull, produce.LastPreparedMs, produce.OutstandingMax, produce.DeliveredInWindow));
        Assert.Equal([new("Local_QueueFull", 7616)], produce.Rejections);
        Assert.Empty(produce.FailedTerminals);
    }

    [Fact]
    public void Given_AKillAfter7325Messages_When_Judged_Then_TheLastOneIsPreparedAndNotAccepted()
    {
        JournalBuilder journal = JournalBuilder.Started();
        for (int index = 0; index < 7325; index++)
        {
            journal.Prepared(index, index * 5);
            if (index < 7324) journal.Accepted(index, index * 5);
        }
        var produce = Judge(journal).Produce!;
        Assert.Equal((7325, 7324, null, null, 36620L, 7324, 0),
            (produce.Prepared, produce.Accepted, produce.FirstQueueFullMs, produce.AcceptedBeforeQueueFull, produce.LastPreparedMs, produce.OutstandingMax, produce.DeliveredInWindow));
        Assert.Empty(produce.Rejections);
    }

    [Fact]
    public void Given_NoLoad_When_Judged_Then_TheWarmupIsInNoCount()
    {
        var produce = Judge(JournalBuilder.Started()).Produce!;
        Assert.Equal((0, 0, null, null, null, 0, 0),
            (produce.Prepared, produce.Accepted, produce.FirstQueueFullMs, produce.AcceptedBeforeQueueFull, produce.LastPreparedMs, produce.OutstandingMax, produce.DeliveredInWindow));
    }

    // `terminal` can precede `accepted`: such a message was never outstanding. The first full queue sets the time.
    [Fact]
    public void Given_InterleavedRecords_When_Judged_Then_EachMessageIsCountedOnce()
    {
        var produce = Judge(JournalBuilder.Started()
            .Prepared(0, 1).Accepted(0, 1).Prepared(1, 2).Terminal(1, "Local_MsgTimedOut", 2).Accepted(1, 2).Prepared(2, 3).Accepted(2, 3)
            .Terminal(0, "Local_MsgTimedOut", 4).Prepared(3, 5).Accepted(3, 5).Prepared(4, 6).Rejected(4, "Local_Fail", 6).Prepared(5, 7.9999).Rejected(5, milliseconds: 7.9999)
            .Prepared(6, 9).Accepted(6, 9).Prepared(7, 10).Rejected(7, milliseconds: 10).Terminal(2, "Local_PurgeQueue", 11)).Produce!;
        Assert.Equal((8, 5, 7L, 4, 10L, 3, 0),
            (produce.Prepared, produce.Accepted, produce.FirstQueueFullMs, produce.AcceptedBeforeQueueFull, produce.LastPreparedMs, produce.OutstandingMax, produce.DeliveredInWindow));
        Assert.Equal([new("Local_Fail", 1), new("Local_QueueFull", 2)], produce.Rejections);
        Assert.Equal([new("Local_MsgTimedOut", 2), new("Local_PurgeQueue", 1)], produce.FailedTerminals);
    }

    [Fact]
    public void Given_ADeliveryWithinTheLateLimit_When_Judged_Then_ItIsCounted()
    {
        var produce = Judge(JournalBuilder.Started().Prepared(0, 1).Accepted(0, 1).Terminal(0, "NoError", 2), expected: Expected() with { LateDeliveryMs = 1000 }).Produce!;
        Assert.Equal(1, produce.DeliveredInWindow);
        Assert.Empty(produce.FailedTerminals);
    }

    // Before the first collection the runtime reports the heap as 0, which is no reading.
    [Theory]
    [InlineData(0, 0, 0, null)]
    [InlineData(1, 0, 0, 7L)]
    [InlineData(0, 1, 0, 7L)]
    [InlineData(0, 0, 1, 7L)]
    public void Given_CollectionCounts_When_MemoryIsRead_Then_HeapFiguresBeforeTheFirstCollectionAreNull(long gen0, long gen1, long gen2, long? expected)
    {
        var memory = Judge(JournalBuilder.Started().Memory(("gc_heap_size_bytes", 7), ("gc_committed_bytes", 7), ("gc_total_memory_bytes", 9),
            ("gc_gen0_collections", gen0), ("gc_gen1_collections", gen1), ("gc_gen2_collections", gen2))).Memory!;
        Assert.Equal((expected, expected, 9L), (memory.Last["gc_heap_size_bytes"], memory.Last["gc_committed_bytes"], memory.Last["gc_total_memory_bytes"]));
        Assert.Equal((expected, expected), (memory.Maximum["gc_heap_size_bytes"], memory.Maximum["gc_committed_bytes"]));
    }

    [Fact]
    public void Given_MemoryRows_When_Judged_Then_TheLastRowAndEachMaximumAreKept()
    {
        var memory = Judge(JournalBuilder.Started().Memory(("memory_current", 5), ("msg_cnt", 1)).Memory(("memory_current", 9)).Memory(("memory_current", 7), ("memory_peak", 3))).Memory!;
        Assert.Equal(3, memory.Rows);
        Assert.Equal(MemoryKeys, memory.Last.Keys);
        Assert.Equal(MemoryKeys, memory.Maximum.Keys);
        Assert.Equal((7L, 3L, null), (memory.Last["memory_current"], memory.Last["memory_peak"], memory.Last["msg_cnt"]));
        Assert.Equal((9L, 3L, 1L, null), (memory.Maximum["memory_current"], memory.Maximum["memory_peak"], memory.Maximum["msg_cnt"], memory.Maximum["msg_size"]));
    }

    [Fact]
    public void Given_NoMemoryRow_When_Judged_Then_EveryValueIsNull()
    {
        var memory = Judge(JournalBuilder.Started()).Memory!;
        Assert.Equal(0, memory.Rows);
        Assert.Equal(MemoryKeys, memory.Last.Keys);
        Assert.All(memory.Last.Values.Concat(memory.Maximum.Values), value => Assert.Null(value));
    }

    [Fact]
    public void Given_StatisticsReports_When_Judged_Then_TheLargestCountOfConnectedBrokersIsKept()
    {
        Assert.Null(Judge(JournalBuilder.Started()).BrokerCount!.Maximum);
        Assert.Equal(0, Judge(JournalBuilder.Started().Statistics()).BrokerCount!.Maximum);
        Assert.Equal(0, Judge(JournalBuilder.Started().Statistics(("internal", "UP"), ("learned", "DOWN"))).BrokerCount!.Maximum);
        Assert.Equal(3, Judge(JournalBuilder.Started().Statistics(("learned", "UP"), ("configured", "UP"), ("logical", "UP"))).BrokerCount!.Maximum);
        Assert.Equal(2, Judge(JournalBuilder.Started().Statistics(("learned", "UP")).Statistics(("learned", "UP"), ("configured", "UP")).Statistics()).BrokerCount!.Maximum);
    }

    [Theory]
    [InlineData("{}")]
    [InlineData("{\"brokers\":[]}")]
    [InlineData("{\"brokers\":{\"a\":1}}")]
    [InlineData("{\"brokers\":{\"a\":{}}}")]
    [InlineData("{\"brokers\":{\"a\":{\"source\":\"learned\"}}}")]
    [InlineData("{\"brokers\":{\"a\":{\"source\":1,\"state\":\"UP\"}}}")]
    [InlineData("{\"brokers\":{\"a\":{\"source\":\"learned\",\"state\":1}}}")]
    public void Given_AReportWithoutConnectedBrokers_When_Judged_Then_ItCountsNone(string report)
    {
        var repeat = Judge(JournalBuilder.Started().Add("statistics", 0, ("report", JsonNode.Parse(report))));
        AssertValid(repeat, "oom_before_queuefull");
        Assert.Equal(0, repeat.BrokerCount!.Maximum);
    }

    [Fact]
    public void Given_AValidRepeat_When_Judged_Then_PodAndRegistrationFactsAreCopied()
    {
        var judged = ProducerSubjectJudgement.JudgeRepeat(Pod(), Publish(JournalBuilder.Started().Build()), Expected(), Settings, Limits);
        Assert.Equal(new ProducerSubjectPod(PodName(), "uid-1", "OOMKilled", 137, "Completed", 0, false), judged.Result.Pod);
        ProducerSubjectRegistration registration = judged.Result.Registration!;
        Assert.Equal((536870912L, "200000 100000", true, 402653184L), (registration.MemoryMax, registration.CpuMax, registration.ServerGc, registration.GcTotalAvailableMemoryBytes));
        Assert.Empty(registration.GcEnvironment);
        Assert.Equal((Managed, Native), (judged.ManagedVersion, judged.NativeVersion));
    }

    [Fact]
    public void Given_ACpuMaxThatCouldNotBeRead_When_Judged_Then_ItIsRecordedAsNull()
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0]["cpu_max"] = null;
        var repeat = Judge(journal);
        AssertValid(repeat, "oom_before_queuefull");
        Assert.Null(repeat.Registration!.CpuMax);
    }

    [Theory]
    [InlineData("complete_valid", "complete_valid", "complete_valid")]
    [InlineData("complete_valid", "invalid", "invalid")]
    [InlineData("complete_valid", "incomplete", "incomplete")]
    [InlineData("incomplete", "invalid", "invalid")]
    [InlineData("invalid", "incomplete", "invalid")]
    public void Given_RepeatStatuses_When_ThePhaseIsClosed_Then_InvalidBeatsIncompleteBeatsValid(string first, string second, string expected) =>
        Assert.Equal(expected, ProducerSubjectJudgement.PhaseStatus([Repeat(first).Result, Repeat(second).Result]));

    [Fact]
    public void Given_Versions_When_ThePhaseIsClosed_Then_OnlyOneSharedByTheValidRepeatsIsReported()
    {
        Assert.Equal("a", ProducerSubjectJudgement.CommonVersion([Repeat("invalid", "b"), Repeat("complete_valid", "a"), Repeat("complete_valid", "a")], repeat => repeat.NativeVersion));
        Assert.Null(ProducerSubjectJudgement.CommonVersion([Repeat("complete_valid", "a"), Repeat("complete_valid", "b")], repeat => repeat.NativeVersion));
        Assert.Null(ProducerSubjectJudgement.CommonVersion([Repeat("invalid", "a")], repeat => repeat.NativeVersion));
        Assert.Null(ProducerSubjectJudgement.CommonVersion([], repeat => repeat.NativeVersion));
    }

    private static ProducerSubjectJudgedRepeat Repeat(string status, string? native = null) =>
        new(new(1, status, [], null, new(null, null, null, null, null, null, null), null, null, null, null, null), null, native);

    private const string HeapLimit = "K03-heap-limit";

    private static ProducerSubjectRepeat JudgeHeapLimit(JournalBuilder journal, ProducerSubjectPodEvidence? pod = null, string phase = "C1") =>
        Judge(Publish(journal.Build(), phase: phase, scenario: HeapLimit), pod ?? Pod(phase: phase), Expected(phase, HeapLimit));

    private static JournalBuilder HeapLimitJournal(string phase = "C1") => JournalBuilder.Started(phase: phase, scenario: HeapLimit);

    [Theory]
    [InlineData("C0", "{}", true)]
    [InlineData("C0", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x2F\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x2F\"}", true)]
    [InlineData("C1", "{}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x2f\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"2F\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x2E\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x30\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimit\":\"0x2F\"}", false)]
    [InlineData("C1", "{\"DOTNET_GCHeapHardLimitPercent\":\"0x2F\",\"DOTNET_gcServer\":\"1\"}", false)]
    public void Given_TheHeapLimitScenario_When_TheGcVariablesAreRead_Then_OnlyTheConfigurationsOwnAreAccepted(string phase, string json, bool valid)
    {
        JournalBuilder journal = HeapLimitJournal(phase);
        journal.Records[0]["gc_environment"] = JsonNode.Parse(json);
        var repeat = JudgeHeapLimit(journal, phase: phase);
        if (valid) AssertValid(repeat, "oom_killed");
        else AssertInvalid(repeat, "configuration_mismatch");
    }

    [Fact]
    public void Given_K03Producer_When_TheHeapLimitVariableIsSet_Then_ItIsAMismatch()
    {
        JournalBuilder journal = JournalBuilder.Started();
        journal.Records[0]["gc_environment"] = new JsonObject { ["DOTNET_GCHeapHardLimitPercent"] = "0x2F" };
        AssertInvalid(Judge(journal), "configuration_mismatch");
    }

    // The available-memory figure is recorded only (ADR-024, "Configuration fidelity").
    [Fact]
    public void Given_AnyAvailableMemoryFigure_When_TheHeapLimitRepeatIsJudged_Then_ItStaysValid()
    {
        JournalBuilder journal = HeapLimitJournal();
        journal.Records[0]["gc_total_available_memory_bytes"] = 1;
        AssertValid(JudgeHeapLimit(journal), "oom_killed");
    }

    [Theory]
    [InlineData("Local_QueueFull", "OOMKilled", 137, false, "oom_killed")]
    [InlineData(null, "OOMKilled", 137, false, "oom_killed")]
    [InlineData("Local_QueueFull", "Error", 70, false, "managed_oom")]
    [InlineData(null, "Error", 70, false, "managed_oom")]
    [InlineData("Local_QueueFull", "Completed", 0, true, "survived")]
    [InlineData(null, "Completed", 0, true, "queue_not_full")]
    [InlineData("Local_MsgSizeTooLarge", "Completed", 0, true, "queue_not_full")]
    // Evidence that satisfies more than one row takes the first: a kill, then a managed error, then a full queue.
    [InlineData(null, "OOMKilled", 70, false, "oom_killed")]
    [InlineData("Local_QueueFull", "OOMKilled", 70, false, "oom_killed")]
    [InlineData("Local_QueueFull", "OOMKilled", 0, true, "oom_killed")]
    [InlineData("Local_QueueFull", "Error", 70, true, "managed_oom")]
    public void Given_TheHeapLimitScenario_When_AProducerEnds_Then_TheFirstEndingOfItsTableIsGiven(
        string? code, string reason, int exitCode, bool producerEnd, string ending)
    {
        JournalBuilder journal = HeapLimitJournal().Prepared(0);
        if (code is not null) journal.Rejected(0, code);
        if (producerEnd) journal.Add("producer_end");
        AssertValid(JudgeHeapLimit(journal, Pod(reason: reason, exitCode: exitCode)), ending);
    }

    [Theory]
    [InlineData("OOMKilled", 137, true)]
    [InlineData("Error", 70, false)]
    public void Given_TheHeapLimitScenarioAndATornRecord_When_Judged_Then_OnlyAKillExcusesIt(string reason, int exitCode, bool valid)
    {
        JournalBuilder journal = HeapLimitJournal();
        journal.Torn = "{";
        var repeat = JudgeHeapLimit(journal, Pod(reason: reason, exitCode: exitCode));
        if (valid) AssertValid(repeat, "oom_killed");
        else AssertInvalid(repeat, "journal_invalid");
    }

    // The same evidence keeps K03-producer's ending under K03-producer: the table follows the scenario, not the journal.
    [Theory]
    [InlineData("OOMKilled", 137)]
    [InlineData("Error", 70)]
    public void Given_K03ProducerAndAFullQueue_When_TheProducerEnds_Then_ItsOwnEndingIsGiven(string reason, int exitCode) =>
        AssertValid(Judge(JournalBuilder.Started().Prepared(0).Rejected(0), Pod(reason: reason, exitCode: exitCode)), "queuefull_before_oom");

    // Synthetic journals with the counts and times of cluster trial run 51916273839 (plan of issue #1024, section 7).
    [Theory]
    [InlineData(1348, 16960, "OOMKilled", 137, "oom_killed")]
    [InlineData(20608, 16961, "Completed", 0, "survived")]
    public void Given_TheTrialsCounts_When_Judged_Then_TheyAreThoseOfTheJournal(int rejections, int firstMs, string reason, int exitCode, string ending)
    {
        JournalBuilder journal = HeapLimitJournal();
        for (int index = 0; index < 3392 + rejections; index++)
        {
            double at = index < 3392 ? index * 5 : firstMs + (index - 3392) * 5;
            journal.Prepared(index, at);
            if (index < 3392) journal.Accepted(index, at);
            else journal.Rejected(index, milliseconds: at);
        }
        if (exitCode == 0) journal.Add("producer_end", 120000);
        var repeat = JudgeHeapLimit(journal, Pod(reason: reason, exitCode: exitCode));
        AssertValid(repeat, ending);
        Assert.Equal((3392, (long)firstMs), (repeat.Produce!.Accepted, repeat.Produce.FirstQueueFullMs));
        Assert.Equal([new("Local_QueueFull", rejections)], repeat.Produce.Rejections);
    }

}
