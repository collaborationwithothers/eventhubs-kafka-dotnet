using Parchwell.Verifier.VerifyRun.SingleAction;
using Xunit;

#pragma warning disable CA1707
namespace Parchwell.Verifier.Tests.SingleAction;

public sealed class ProbeV2ErrorTotalsTests
{
    private const string Refused = "refused.";
    private const string Down = "1/1 brokers are down";

    private static ProbeV2Error Error(int code,string origin,string reason,long at) => new(code,false,origin,reason,at,1);
    private static ProbeV2ErrorTotal Entry(int code,string origin,string text,int count,long first,long last) => new(code,false,origin,text,count,first,last);

    // 32 rows, two entries that the rows back, and one entry for errors after the 32nd.
    internal static (ProbeV2Error[] Rows,ProbeV2ErrorTotal[] Totals) Long() => (
        [Error(29,"broker",Refused,440),Error(-187,"local",Down,440),.. Enumerable.Range(0,30).Select(index => Error(29,"broker",Refused,490 + 50 * index))],
        [Entry(29,"broker",Refused,31,440,1940),Entry(-187,"local",Down,1,440,440),Entry(-195,"local","late",2,2000,2100)]);
    private static (ProbeV2Error[] Rows,ProbeV2ErrorTotal[] Totals) Short() => (
        [Error(29,"broker",Refused,440),Error(29,"broker",Refused,490),Error(-187,"local",Down,440)],
        [Entry(29,"broker",Refused,2,440,490),Entry(-187,"local",Down,1,440,440)]);

    private static bool Defective((ProbeV2Error[] Rows,ProbeV2ErrorTotal[]? Totals) value) => ProbeV2ErrorTotals.Defective("A06","action",
        new(1,"required","pod-r1","produce_one",true,10,1000,new Dictionary<string,string>(StringComparer.Ordinal),[],null,null,null,new(0,0,null),
            "success",null,value.Rows,[],[],value.Totals));

    private static ProbeV2ErrorTotal[] With(ProbeV2ErrorTotal[] totals,int index,Func<ProbeV2ErrorTotal,ProbeV2ErrorTotal> change) =>
        totals.Select((entry,at) => at == index ? change(entry) : entry).ToArray();
    private static IEnumerable<ProbeV2ErrorTotal> Others(ProbeV2ErrorTotal like,int number) =>
        Enumerable.Range(0,number).Select(index => like with { Text = "other " + index });

    [Theory]
    [InlineData("no_totals")]
    [InlineData("seventeen")][InlineData("duplicate")]
    [InlineData("code")][InlineData("origin")][InlineData("bytes")][InlineData("ending")][InlineData("count")][InlineData("first")][InlineData("last")]
    [InlineData("no_entry")][InlineData("count_low")][InlineData("first_time")][InlineData("first_time_early")][InlineData("multibyte")][InlineData("equal_count_last_after")][InlineData("equal_count_last")][InlineData("last_time")]
    [InlineData("sum")]
    [InlineData("short_without_row")][InlineData("early_without_row")]
    public void Given_Totals_When_Judged_Then_EachDefectIsInvalid(string defect)
    {
        var (rows,totals) = defect is "sum" or "short_without_row" ? Short() : Long();
        var third = defect is "sum" or "short_without_row" ? Long().Totals[2] : totals[2];
        ProbeV2ErrorTotal[]? changed = defect switch
        {
            "no_totals" => null,
            "seventeen" => [.. totals,.. Others(third,14)],
            "duplicate" => [.. totals,third],
            "code" => With(totals,2,x => x with { Code = 0 }),
            "origin" => With(totals,2,x => x with { Origin = "construction" }),
            "bytes" => With(totals,2,x => x with { Text = new string('x',1025) }),
            "ending" => With(totals,2,x => x with { Text = "late (after 1ms in state CONNECT)" }),
            "count" => With(totals,2,x => x with { Count = 0 }),
            "first" => With(totals,2,x => x with { FirstElapsedMs = -1 }),
            "last" => With(totals,2,x => x with { LastElapsedMs = 1999 }),
            "no_entry" => [totals[0],totals[2]],
            "count_low" => With(totals,0,x => x with { Count = 30 }),
            "first_time" => With(totals,0,x => x with { FirstElapsedMs = 441 }),
            "first_time_early" => With(totals,0,x => x with { FirstElapsedMs = 439 }),
            // 513 characters and 1026 bytes: the limit counts bytes.
            "multibyte" => With(totals,2,x => x with { Text = new string('\u00e9',513) }),
            "equal_count_last" => With(totals,0,x => x with { LastElapsedMs = 1950 }),
            "equal_count_last_after" => With(totals,0,x => x with { LastElapsedMs = 1941 }),
            "last_time" => With(totals,0,x => x with { Count = 32,LastElapsedMs = 1939 }),
            "sum" => With(totals,0,x => x with { Count = 3 }),
            "short_without_row" => [.. totals,third],
            "early_without_row" => With(totals,2,x => x with { FirstElapsedMs = 1939 }),
            _ => throw new ArgumentOutOfRangeException(nameof(defect))
        };
        Assert.True(Defective((rows,changed)));
    }

    [Fact]
    public void Given_ConsistentTotals_When_Judged_Then_NoDefect()
    {
        var (rows,totals) = Long();
        Assert.False(Defective((rows,totals)));
        Assert.False(Defective(Short()));
        Assert.False(Defective(([],[])));
        Assert.False(Defective((rows,[.. totals,.. Others(totals[2],12),totals[2] with { Text = new string('x',1024) }])));
        ProbeV2Error[] mixed = [Error(29,"broker","x",10),Error(-195,"local","x",20),Error(29,"broker","x",30),new(29,true,"broker","x",40,1)];
        Assert.False(Defective((mixed,[Entry(29,"broker","x",2,10,30),Entry(-195,"local","x",1,20,20),new(29,true,"broker","x",1,40,40)])));
    }

    [Theory]
    [InlineData(1940)][InlineData(2000)]
    public void Given_ErrorsAfterTheLastRow_When_Judged_Then_NoDefect(long first)
    {
        var (rows,totals) = Long();
        // An entry that has rows may count more errors than them, and may end with its last row.
        Assert.False(Defective((rows,With(totals,0,x => x with { Count = 32,LastElapsedMs = 1940 }))));
        // A new text may first appear in the same millisecond as the last row.
        Assert.False(Defective((rows,With(totals,2,x => x with { FirstElapsedMs = first }))));
    }

    [Fact]
    public void Given_TotalsOfExactlyTheRows_When_TheRowsAreFull_Then_NoDefect()
    {
        var (rows,totals) = Long();
        Assert.False(Defective((rows,[totals[0],totals[1]])));
    }

    [Theory]
    [InlineData(-187,false,"local")][InlineData(-195,true,"local")][InlineData(-195,false,"broker")]
    public void Given_EntriesThatShareOnlyText_When_Judged_Then_EachKeyPartKeepsThemApart(int code,bool fatal,string origin)
    {
        ProbeV2Error[] rows = [Error(-195,"local","x",10),new(code,fatal,origin,"x",20,1)];
        Assert.False(Defective((rows,[Entry(-195,"local","x",1,10,10),new(code,fatal,origin,"x",1,20,20)])));
    }

    // Each limit just below and just above it, on the side that no other case covers.
    [Theory]
    [InlineData("fifteen_entries")][InlineData("bytes_1023")][InlineData("code_above_zero")][InlineData("code_below_zero")]
    [InlineData("first_above_zero")][InlineData("late_first_just_after")][InlineData("late_last_just_after")][InlineData("thirty_three_rows")]
    [InlineData("last_just_after_first")][InlineData("sum_thirty_three")][InlineData("empty_text")]
    public void Given_TotalsBesideALimit_When_Judged_Then_NoDefect(string limit)
    {
        var (rows,totals) = Long();
        var value = limit switch
        {
            "fifteen_entries" => (rows,[.. totals,.. Others(totals[2],12)]),
            "bytes_1023" => (rows,With(totals,2,x => x with { Text = new string('x',1023) })),
            "code_above_zero" => (rows,With(totals,2,x => x with { Code = 1 })),
            "code_below_zero" => (rows,With(totals,2,x => x with { Code = -1 })),
            "first_above_zero" => ([Error(29,"broker",Refused,1)],[Entry(29,"broker",Refused,1,1,1)]),
            "late_first_just_after" => (rows,With(totals,2,x => x with { FirstElapsedMs = 1941 })),
            "late_last_just_after" => (rows,With(totals,0,x => x with { Count = 32,LastElapsedMs = 1941 })),
            "thirty_three_rows" => ((ProbeV2Error[])[.. rows,Error(29,"broker",Refused,1990)],With(totals,0,x => x with { Count = 32,LastElapsedMs = 1990 })),
            "last_just_after_first" => (rows,With(totals,2,x => x with { LastElapsedMs = 2001 })),
            "sum_thirty_three" => (rows,With(totals,2,x => x with { Count = 1,LastElapsedMs = 2000 })),
            "empty_text" => (rows,With(totals,2,x => x with { Text = "" })),
            _ => throw new ArgumentOutOfRangeException(nameof(limit))
        };
        Assert.False(Defective(value));
    }

    [Fact]
    public void Given_ErrorAtTimeZero_When_Judged_Then_NoDefect() =>
        Assert.False(Defective(([Error(29,"broker",Refused,0)],[Entry(29,"broker",Refused,1,0,0)])));

    [Fact]
    public void Given_OneRowBelowTheLimit_When_TotalsCountMore_Then_ItIsADefect()
    {
        var rows = Long().Rows.Take(31).ToArray();
        Assert.True(Defective((rows,[Entry(29,"broker",Refused,32,440,1890),Entry(-187,"local",Down,1,440,440)])));
        Assert.False(Defective((rows,[Entry(29,"broker",Refused,30,440,1890),Entry(-187,"local",Down,1,440,440)])));
    }

    // The same cases as the client's test of its own copy of the rule.
    [Theory]
    [InlineData("x (after 0ms in state AUTH_REQ)","x")]
    [InlineData("x (after 30038ms in state CONNECT, 3 identical error(s) suppressed)","x")]
    [InlineData("x (after 1ms in state AUTH_REQ) y","x (after 1ms in state AUTH_REQ) y")]
    [InlineData("x (after ms in state A)","x (after ms in state A)")]
    [InlineData("x (after 1ms in state AUTH_REQ)\n","x (after 1ms in state AUTH_REQ)\n")]
    [InlineData("x","x")]
    public void Given_ErrorText_When_Compared_Then_OnlyTheEndingIsRemoved(string reason,string text) =>
        Assert.Equal(text,ProbeV2ErrorTotals.WithoutEnding(reason));
}
