using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.VerifyRun.Consumer.Judgement;
using Xunit;
using F = Parchwell.Verifier.Tests.Consumer.ConsumerJudgementFixture;
using O = Parchwell.Verifier.Tests.Consumer.ConsumerOverlapJudgementTests;

namespace Parchwell.Verifier.Tests.Consumer;

#pragma warning disable CA1707
/// <summary>
/// The holdings rule of ADR-022 Amendment 2 ("Holdings"; plan c07-run 3D.2, test V3): under <c>cooperative-sticky</c> an <c>assigned</c> row adds its partitions to the member's holding,
/// under eager assignment it replaces it, and a <c>revoked</c> or <c>lost</c> row removes its partitions under both.
/// </summary>
public sealed class ConsumerCooperativeJudgementTests
{
    private static ConsumerMember Member(params ConsumerRow[] rows) => F.WithRows(F.Member("subject", O.Settings(true), [], []), rows);

    private static ConsumerRow[] Rows() =>
        [O.Part("subject", "assigned", [0, 1], F.Time), O.Part("subject", "assigned", [2], F.Time.AddSeconds(1)), O.Part("subject", "revoked", [1], F.Time.AddSeconds(2))];

    [Fact]
    public void Given_CooperativeConfiguration_When_AssignedRowsAreIncrementalAndOneIsRevoked_Then_TheHoldingIsTheirSum() =>
        Assert.Equal([0, 2], ConsumerJudgement.Held(Member(Rows()), 2, true).Order());

    [Fact]
    public void Given_EagerConfiguration_When_TheSameRowsAreReplayed_Then_TheLastAssignedRowIsTheHolding() =>
        Assert.Equal([2], ConsumerJudgement.Held(Member(Rows()), 2, false).Order());

    [Theory]
    [InlineData(0, true, new[] { 0, 1 })]
    [InlineData(1, true, new[] { 0, 1, 2 })]
    [InlineData(0, false, new[] { 0, 1 })]
    [InlineData(1, false, new[] { 2 })]
    public void Given_ASequenceLimit_When_HeldIsAsked_Then_OnlyRowsUpToItAreReplayed(long sequence, bool cooperative, int[] expected) =>
        Assert.Equal(expected, ConsumerJudgement.Held(Member(Rows()), sequence, cooperative).Order());

    [Theory]
    [InlineData("revoked", true)]
    [InlineData("lost", true)]
    [InlineData("revoked", false)]
    [InlineData("lost", false)]
    public void Given_ARevokedOrLostRow_When_Replayed_Then_ItRemovesItsPartitionsWhateverTheAssignor(string kind, bool cooperative)
    {
        ConsumerMember member = Member(O.Part("subject", "assigned", [0, 1, 2], F.Time), O.Part("subject", kind, [0, 2], F.Time.AddSeconds(1)));
        Assert.Equal([1], ConsumerJudgement.Held(member, 1, cooperative).Order());
    }

    [Fact]
    public void Given_ARevokedRowOfAPartitionNotHeld_When_Replayed_Then_TheHoldingIsUnchanged() =>
        Assert.Equal([0], ConsumerJudgement.Held(Member(O.Part("subject", "assigned", [0], F.Time), O.Part("subject", "revoked", [5], F.Time.AddSeconds(1))), 1, true).Order());

    [Fact]
    public void Given_ARowOtherThanAPartitionEventAmongTheRows_When_Replayed_Then_ItIsIgnored() =>
        Assert.Equal([0, 1], ConsumerJudgement.Held(Member(O.Part("subject", "assigned", [0, 1], F.Time), F.Processed("subject", 100)), 1, true).Order());

    [Fact]
    public void Given_NoRows_When_Replayed_Then_TheHoldingIsEmpty() =>
        Assert.Empty(ConsumerJudgement.Held(Member([]), 5, true));

    [Fact]
    public void Given_CooperativeIncrementalStartAssignment_When_TheOverlapRepeatIsJudged_Then_TheStartCheckAcceptsIt()
    {
        // The first instance holds partition 0 by two incremental rows before the start line; under eager reading only the last row, partition 1, would count and partition 0 would be unheld.
        ConsumerRow[] first = [O.Part("subject", "assigned", [0], F.Time), O.Part("subject", "assigned", [1], F.Time.AddSeconds(0.5)), F.Processed("subject", 100), F.Processed("subject", 101), O.StopRow(), F.Commit("subject", 110)];
        foreach ((bool cooperative, string status) in new[] { (true, "complete_valid"), (false, "invalid") })
        {
            ConsumerJudgementRequest request = O.Build(cooperative: cooperative, first: first);
            request = request with { Snapshot = request.Snapshot! with { Members = request.Snapshot.Members.Select(m => m.Role == "subject" ? m with { FirstReadLastRowSequence = 1, SecondReadLastRowSequence = 1 } : m).ToArray() } };
            System.Text.Json.JsonElement block = O.Judge(request);
            Assert.Equal(status, block.GetProperty("status").GetString());
            if (!cooperative) Assert.Contains("consumer_start_assignment_invalid", block.GetProperty("reasons").EnumerateArray().Select(e => e.GetString()));
        }
    }
}
