using System.Globalization;
using System.Security.Cryptography;
using Azure.Storage.Blobs;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Phase;
using Parchwell.Verifier.Common.SingleAction;
using Parchwell.Verifier.Common.Storage;

namespace Parchwell.Verifier.VerifyRun.ProducerSubject;

/// <summary>Reads what the producer pods' publishers left in the run's ledger container.</summary>
internal interface IProducerSubjectLedger
{
    /// <summary>Reads one blob, or gives null when it does not exist.</summary>
    /// <exception cref="InvalidDataException">The blob is longer than <paramref name="maximum"/> bytes.</exception>
    Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken token);
}

internal sealed class BlobProducerSubjectLedger(BlobContainerClient container) : IProducerSubjectLedger
{
    public Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken token) =>
        BoundedBlobReader.ReadAsync(container.GetBlobClient(path), maximum, token);
}

/// <summary>Resolves the Kafka client settings the scenario gives one producer pod, independently of what the pod recorded.</summary>
internal sealed class ProducerSubjectSettingsResolver(ProducerSubjectJudgeOptions options)
{
    internal IReadOnlyDictionary<string, string> Resolve(LoadedScenario scenario, string podName)
    {
        var services = new ServiceCollection();
        services.AddParchwellKafka(KafkaClientRole.LoadGenProducer, value =>
        {
            value.NamespaceName = options.NamespaceName;
            value.ClientId = podName;
        });
        using ServiceProvider provider = services.BuildServiceProvider();
        return new ScenarioResolver(provider.GetRequiredService<KafkaConfigurationFactory>()).Resolve(scenario)
            .Configurations[options.ConfigurationId].Roles[KafkaClientRole.LoadGenProducer].Settings
            .ToDictionary(setting => setting.Key, setting => setting.Value.Value, StringComparer.Ordinal);
    }
}

/// <summary>Judges the five repeats of one producer-subject phase and writes the phase's candidate.</summary>
internal sealed class ProducerSubjectJudgeHandler(ProducerSubjectJudgeOptions options, IProducerSubjectLedger ledger, IVerifierArtifactStore store,
    ScenarioLoader loader, ProducerSubjectSettingsResolver resolver, TimeProvider clock)
{
    internal async Task<ProducerSubjectCandidateReference> ExecuteAsync(CancellationToken cancellationToken)
    {
        LoadedScenario scenario = await loader.LoadAsync(options.ScenarioId, cancellationToken).ConfigureAwait(false);
        ProducerSubjectDefinition subject = scenario.Definition.ProducerSubject ?? throw new InvalidOperationException("producer_subject_judge_declaration_required");
        var expected = new ProducerSubjectExpectation(options.RunId, options.ScenarioId, options.Phase, options.SourceCommit,
            subject.Topic, subject.StallMode, subject.LateDeliveryMs, subject.MemoryLimitsMib[options.ConfigurationId],
            subject.HeapLimitPercents.TryGetValue(options.ConfigurationId, out int percent) ? percent : null);
        // The queue limit is read from the packaged scenario, so the candidate states it even when no repeat was observed.
        ProducerSubjectHeapLimit? heapLimit = options.ScenarioId == ProducerSubjectJudgeOptions.HeapLimitScenarioId
            ? new(int.Parse(scenario.Definition.Configurations[options.ConfigurationId].Overrides[KafkaClientRole.LoadGenProducer]["queue.buffering.max.kbytes"].Value,
                NumberStyles.None, CultureInfo.InvariantCulture), expected.HeapLimitPercent)
            : null;

        var judged = new List<ProducerSubjectJudgedRepeat>();
        foreach (ProducerSubjectPodEvidence pod in options.Repeats)
        {
            ProducerSubjectPublication publication = await ReadAsync(pod, cancellationToken).ConfigureAwait(false);
            // An observed repeat without a pod name has no publication, so its settings are never compared.
            IReadOnlyDictionary<string, string> settings = pod.PodName is null ? new Dictionary<string, string>() : resolver.Resolve(scenario, pod.PodName);
            judged.Add(ProducerSubjectJudgement.JudgeRepeat(pod, publication, expected, settings, options.Limits));
        }

        ProducerSubjectRepeat[] repeats = [.. judged.Select(repeat => repeat.Result)];
        string status = ProducerSubjectJudgement.PhaseStatus(repeats);
        var candidate = new ProducerSubjectCandidate(1, ProducerSubjectJudgement.Mode, true, options.ScenarioId, options.RunId, options.Phase,
            options.ConfigurationId, options.SourceCommit, options.ImageDigests(), status, null, expected.MemoryLimitMib, heapLimit, expected.StallMode,
            expected.LateDeliveryMs, ProducerSubjectJudgement.CommonVersion(judged, repeat => repeat.ManagedVersion),
            ProducerSubjectJudgement.CommonVersion(judged, repeat => repeat.NativeVersion), repeats);
        byte[] content = SingleActionWire.Write(candidate, options.Limits.MaxCandidateBytes);
        await WithinIoLimitAsync(async token =>
        {
            await store.CreateAsync(PhasePaths.Candidate(options.RunId, options.Phase), content, token).ConfigureAwait(false);
            return true;
        }, cancellationToken).ConfigureAwait(false);
        return new(Convert.ToHexStringLower(SHA256.HashData(content)), status);
    }

    private async Task<ProducerSubjectPublication> ReadAsync(ProducerSubjectPodEvidence pod, CancellationToken cancellationToken)
    {
        if (!pod.Observed || pod.PodName is null) return new(null, null, null);
        string root = string.Create(CultureInfo.InvariantCulture,
            $"{PhaseIdentity.RepeatPrefix(options.RunId, options.Phase, pod.Repeat)}producer-subject/{pod.PodName}/");
        return new(await ReadAsync(root + "manifest.json", options.Limits.MaxControlBytes, cancellationToken).ConfigureAwait(false),
            await ReadAsync(root + "completion.json", options.Limits.MaxControlBytes, cancellationToken).ConfigureAwait(false),
            await ReadAsync(root + "journal.jsonl", options.Limits.MaxJournalBytes, cancellationToken).ConfigureAwait(false));
    }

    // A read that fails or takes too long costs only its own repeat, which becomes `publication_incomplete`.
    private async Task<byte[]?> ReadAsync(string path, long maximum, CancellationToken cancellationToken)
    {
        try { return await WithinIoLimitAsync(token => ledger.ReadAsync(path, maximum, token), cancellationToken).ConfigureAwait(false); }
        catch (Exception exception) when (!cancellationToken.IsCancellationRequested)
        {
            Console.Error.WriteLine($"producer_subject_judge_read_failed:{exception.GetType().Name} scenario_id={options.ScenarioId} run_id={options.RunId} blob={path}");
            return null;
        }
    }

    private async Task<T> WithinIoLimitAsync<T>(Func<CancellationToken, Task<T>> operation, CancellationToken cancellationToken)
    {
        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.Limits.BlobIoSeconds), clock);
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(deadline.Token, cancellationToken);
        return await operation(linked.Token).WaitAsync(linked.Token).ConfigureAwait(false);
    }
}
