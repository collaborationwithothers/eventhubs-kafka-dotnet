using Parchwell.LoadGen.ProducerSubject;
using Xunit;

namespace Parchwell.LoadGen.Tests.ProducerSubject;

#pragma warning disable CA1707 // Binding engineering standards require Given_When_Then names.
public sealed class ProducerCgroupTests : IDisposable
{
    private readonly string directory = ProducerSubjectFixture.TemporaryDirectory();

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private ProducerSubjectCgroup Cgroup(string name, string content)
    {
        File.WriteAllText(Path.Combine(directory, name), content);
        return new ProducerSubjectCgroup(directory);
    }

    [Fact]
    public void Given_PresentFiles_When_Read_Then_ValuesAreReturned()
    {
        Assert.True(Cgroup("cgroup.controllers", "cpu memory\n").IsVersion2);
        Assert.Equal(536870912, Cgroup("memory.max", "536870912\n").MemoryMax);
        Assert.Equal(1024, Cgroup("memory.current", "1024\n").MemoryCurrent);
        Assert.Equal(2048, Cgroup("memory.peak", "2048\n").MemoryPeak);
        Assert.Equal("max 100000", Cgroup("cpu.max", "max 100000\n").CpuMax);
        ProducerSubjectCgroup stat = Cgroup("memory.stat", "anon 10\nfile 20\nfile_mapped 30\n");
        Assert.Equal(10, stat.MemoryStat("anon"));
        Assert.Equal(20, stat.MemoryStat("file"));
        Assert.Equal(2, Cgroup("memory.events", "low 0\noom 1\noom_kill 2\n").OomKill());
    }

    // A cgroup file that cannot be read must never stop the trial: its value is recorded as null.
    [Theory]
    [InlineData(null)]
    [InlineData("max")]
    [InlineData("")]
    [InlineData("-1")]
    [InlineData("oversized")]
    public void Given_MissingOrMalformedFiles_When_Read_Then_ValuesAreNull(string? content)
    {
        if (content == "oversized") content = new string('1', 4097);
        if (content is not null)
            foreach (string name in new[] { "memory.max", "memory.current", "memory.peak", "cpu.max", "memory.stat", "memory.events" })
                File.WriteAllText(Path.Combine(directory, name), content);
        var cgroup = new ProducerSubjectCgroup(directory);

        Assert.False(cgroup.IsVersion2);
        Assert.Null(cgroup.MemoryMax);
        Assert.Null(cgroup.MemoryCurrent);
        Assert.Null(cgroup.MemoryPeak);
        Assert.Null(cgroup.CpuMax);
        Assert.Null(cgroup.MemoryStat("anon"));
        Assert.Null(cgroup.OomKill());
    }
}
#pragma warning restore CA1707
