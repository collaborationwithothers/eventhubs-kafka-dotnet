using System.Collections;
using Parchwell.Scenarios;
using Parchwell.Verifier.VerifyRun.ProducerSubject;
using Xunit;
using static Parchwell.Verifier.Tests.ProducerSubject.ProducerSubjectFixture;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.ProducerSubject;

/// <summary>A judge started with settings outside the contract must stop before it reads or writes anything.</summary>
public sealed class ProducerSubjectJudgeOptionsTests
{
    private const string Prefix = "ProducerSubjectJudge__";

    public static TheoryData<string> Names => new(ProducerSubjectFixture.Environment().Keys.Cast<string>().Where(name => name.StartsWith(Prefix, StringComparison.Ordinal)));

    private static void AssertRefused(Hashtable environment, string name) =>
        Assert.Equal("producer_subject_judge_options:" + name, Assert.Throws<InvalidOperationException>(() => ProducerSubjectJudgeOptions.Read(environment)).Message);

    [Theory]
    [InlineData("C0")]
    [InlineData("C1")]
    public void Given_TheContractsSettings_When_Read_Then_TheyAreAccepted(string phase)
    {
        var options = ProducerSubjectJudgeOptions.Read(ProducerSubjectFixture.Environment(phase));
        Assert.Equal((Run, "K03-producer", phase, phase), (options.RunId, options.ScenarioId, options.Phase, options.ConfigurationId));
        Assert.Equal([1, 2, 3, 4, 5], options.Repeats.Select(repeat => repeat.Repeat));
        Assert.Equal(Pod(phase: phase), options.Repeats[0]);
        Assert.Equal(Limits, options.Limits);
        Assert.Equal(["sha256:" + new string('a', 64), "sha256:" + new string('b', 64)], options.ImageDigests().Values);
        var load = new ScenarioLoadOptions();
        options.CopyTo(load);
        Assert.Equal((1048576, 32, 65536, 100000), (load.MaxDocumentCharacters, load.MaxNestingDepth, load.MaxScalarCharacters, load.MaxParserEvents));
    }

    [Theory]
    [InlineData("K03-producer")]
    [InlineData("K03-heap-limit")]
    public void Given_EitherScenarioOfTheJudge_When_Read_Then_ItIsAccepted(string scenario) =>
        Assert.Equal(scenario, ProducerSubjectJudgeOptions.Read(ProducerSubjectFixture.Environment(scenario: scenario)).ScenarioId);

    [Theory, MemberData(nameof(Names))]
    public void Given_ANameMissingOrBlank_When_Read_Then_ItIsNamed(string name)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[name] = " ";
        AssertRefused(environment, name[Prefix.Length..]);
        environment.Remove(name);
        AssertRefused(environment, name[Prefix.Length..]);
    }

    [Theory]
    [InlineData("ProducerSubjectJudge__Unknown", "Unknown")]
    [InlineData("ProducerSubjectJudge__Limits__Unknown", "Limits__Unknown")]
    [InlineData("producersubjectjudge__RunId", "RunId")]
    [InlineData("Verifier__Mode", "Verifier__Mode")]
    [InlineData("verifier__Mode", "verifier__Mode")]
    [InlineData("ProducerSubject__RunId", "ProducerSubject__RunId")]
    [InlineData("IdleObservationJudge__RunId", "IdleObservationJudge__RunId")]
    [InlineData("LoadGen__RunId", "LoadGen__RunId")]
    public void Given_AnUnknownNameOrAnotherWorkersPrefix_When_Read_Then_ItIsNamed(string name, string reported)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[name] = "synthetic";
        AssertRefused(environment, reported);
    }

    [Theory]
    [InlineData("ScenarioId", "K03")]
    [InlineData("ScenarioId", "K03-heap")]
    [InlineData("ScenarioId", "k03-heap-limit")]
    [InlineData("RunId", "UPPER")]
    [InlineData("Phase", "C3")]
    [InlineData("Phase", "probe")]
    [InlineData("SourceCommit", "abc")]
    [InlineData("JobName", "k03-producer-1-1-c0-judge")]
    [InlineData("PodName", "other-pod")]
    [InlineData("PodName", "k03-producer-1-1-c1-judge-a/b")]
    [InlineData("PodUid", "a\nb")]
    [InlineData("NamespaceName", "azure-ns")]
    [InlineData("NamespaceName", "a.b")]
    [InlineData("ServiceAccount", "probe")]
    [InlineData("WorkloadIdentityClientId", "x")]
    [InlineData("ScenarioRoot", "relative")]
    [InlineData("BlobServiceUri", "http://example.test/")]
    [InlineData("BlobServiceUri", "https://example.test/path")]
    [InlineData("BlobServiceUri", "https://user@example.test/")]
    [InlineData("BlobServiceUri", "https://example.test/?x=1")]
    [InlineData("LedgerContainer", "verifier")]
    [InlineData("VerifierContainer", "ledger")]
    [InlineData("LoadGenImage", "registry.test/loadgen:latest")]
    [InlineData("VerifierImage", "registry.test/verifier:latest")]
    [InlineData("Limits__ProcessLifetimeSeconds", "661")]
    [InlineData("Limits__BlobIoSeconds", "29")]
    [InlineData("Limits__CleanupSeconds", "11")]
    [InlineData("Limits__MaxJournalBytes", "67108865")]
    [InlineData("Limits__MaxRecordBytes", "262143")]
    [InlineData("Limits__MaxControlBytes", "65537")]
    [InlineData("Limits__MaxCandidateBytes", "16777217")]
    [InlineData("ScenarioLoadOptions__MaxParserEvents", "100001")]
    public void Given_AValueOutsideTheContract_When_Read_Then_ItsNameIsReportedWithoutTheValue(string name, string value)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[Prefix + name] = value;
        AssertRefused(environment, name);
    }

    [Fact]
    public void Given_AnotherConfigurationThanThePhase_When_Read_Then_ItIsRefused()
    {
        Hashtable environment = ProducerSubjectFixture.Environment("C0");
        environment[Prefix + "ConfigurationId"] = "C1";
        AssertRefused(environment, "ConfigurationId");
    }

    [Theory]
    [InlineData("AZURE_CLIENT_ID", "11111111-1111-1111-1111-111111111111")]
    [InlineData("AZURE_TENANT_ID", "bad")]
    [InlineData("AZURE_FEDERATED_TOKEN_FILE", "relative")]
    [InlineData("PARCHWELL_SOURCE_COMMIT", "other")]
    [InlineData("PARCHWELL_JOB_NAME", "other")]
    [InlineData("PARCHWELL_POD_NAME", "other")]
    [InlineData("PARCHWELL_POD_UID", "other")]
    public void Given_AnIdentityThatDisagreesWithTheJob_When_Read_Then_ItIsRefused(string name, string value)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[name] = value;
        AssertRefused(environment, name);
    }

    public static TheoryData<string> RefusedEvidence()
    {
        string One(string json) => EvidenceJson([Pod(), Pod(2), Pod(3), Pod(4), Pod(5)]).Replace("\"repeat\":3", json, StringComparison.Ordinal);
        return new(
            "x", "null", "{}", "[]", "[null,null,null,null,null]",
            EvidenceJson(Enumerable.Range(1, 4).Select(repeat => Pod(repeat))),
            EvidenceJson(Enumerable.Range(1, 6).Select(repeat => Pod(repeat))),
            EvidenceJson([Pod(1), Pod(3), Pod(2), Pod(4), Pod(5)]),
            One("\"repeat\":3,\"extra\":1"), One("\"repeat\":3,\"repeat\":3"), One("\"repeat\":\"3\""), One("\"repeat\":null"),
            EvidenceJson(Enumerable.Range(1, 5).Select(repeat => Pod(repeat))).Replace(",\"policy_late\":false", "", StringComparison.Ordinal),
            EvidenceJson(Enumerable.Range(1, 5).Select(repeat => Pod(repeat))).Replace("\"observed\":true", "\"observed\":null", StringComparison.Ordinal),
            EvidenceJson(Enumerable.Range(1, 5).Select(repeat => Pod(repeat) with { PodName = "a/../b" })),
            EvidenceJson(Enumerable.Range(1, 5).Select(repeat => Pod(repeat) with { PodUid = "" })));
    }

    [Theory, MemberData(nameof(RefusedEvidence))]
    public void Given_RepeatEvidenceOfAnotherShape_When_Read_Then_ItIsRefused(string evidence)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[Prefix + "RepeatEvidence"] = evidence;
        AssertRefused(environment, "RepeatEvidence");
    }

    [Theory]
    [InlineData(16384, true)]
    [InlineData(16385, false)]
    public void Given_RepeatEvidenceAtItsLimit_When_Read_Then_OnlyALongerValueIsRefused(int length, bool accepted)
    {
        Hashtable environment = ProducerSubjectFixture.Environment();
        environment[Prefix + "RepeatEvidence"] = ((string)environment[Prefix + "RepeatEvidence"]!).PadRight(length);
        if (accepted) Assert.Equal(5, ProducerSubjectJudgeOptions.Read(environment).Repeats.Length);
        else AssertRefused(environment, "RepeatEvidence");
    }

    [Fact]
    public void Given_ARepeatThatDidNotRun_When_Read_Then_ItsNullsAreAccepted() =>
        Assert.Equal(NotObserved(5), ProducerSubjectJudgeOptions.Read(ProducerSubjectFixture.Environment(pods: [Pod(1), Pod(2), Pod(3), Pod(4), NotObserved(5)])).Repeats[4]);
}
