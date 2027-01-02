using System.Globalization;
using System.Security.Cryptography;
using Microsoft.Extensions.DependencyInjection;
using Parchwell.Kafka.Configuration;
using Parchwell.Scenarios;
using Parchwell.Verifier.Common.Serialization;
using Parchwell.Verifier.Common.Storage;

namespace Parchwell.Verifier.VerifyRun.SingleAction;

internal interface IProbeV2Inputs
{
    Task<byte[]?> ReadAsync(string path, int maximum, CancellationToken cancellationToken);
}

internal sealed class ProbeV2Inputs : IProbeV2Inputs
{
    public async Task<byte[]?> ReadAsync(string path, int maximum, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (File.Exists(path)) return await FileBytesAsync(path, maximum, cancellationToken).ConfigureAwait(false);
        if (Path.GetFileName(path) != "capture.json") return null;
        using var combined = new MemoryStream();
        for (int part = 0; part < 4; part++)
        {
            string partPath = path + ".part" + part;
            if (!File.Exists(partPath)) return null;
            byte[] bytes = await FileBytesAsync(partPath, 524288, cancellationToken).ConfigureAwait(false);
            if (combined.Length + bytes.Length > maximum) throw new InputLimitExceededException("v2_capture_limit");
            await combined.WriteAsync(bytes, cancellationToken).ConfigureAwait(false);
        }
        return combined.ToArray();
    }
    private static async Task<byte[]> FileBytesAsync(string path, int maximum, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        await using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 4096, FileOptions.Asynchronous);
        if (stream.Length > maximum) throw new InputLimitExceededException("v2_capture_limit");
        byte[] bytes = new byte[checked((int)stream.Length)];
        await stream.ReadExactlyAsync(bytes,cancellationToken).ConfigureAwait(false);
        if (stream.ReadByte() != -1) throw new InputLimitExceededException("v2_input_changed");
        return bytes;
    }
}

internal sealed class ProbeV2Resolver(ProbeV2Options options)
{
    internal ResolvedRoleConfiguration Resolve(LoadedScenario scenario,string client,string configuration,KafkaClientRole role)
    {
        var services = new ServiceCollection();
        foreach (var declared in scenario.Definition.Roles)
            services.AddParchwellKafka(declared,value =>
            {
                value.NamespaceName = options.NamespaceName; value.ClientId = client;
                value.EnrichmentGroupId = $"probe-v2-{options.RunId}-{options.ScenarioId.ToLowerInvariant()}-{configuration.ToLowerInvariant()}";
            });
        using var provider = services.BuildServiceProvider();
        return new ScenarioResolver(provider.GetRequiredService<KafkaConfigurationFactory>()).Resolve(scenario).Configurations[configuration].Roles[role];
    }
}

internal sealed record ProbeV2Publication(string CandidateName, string CandidateSha256);

internal sealed class ProbeV2Handler(ProbeV2Options options, IProbeV2Inputs inputs, IVerifierArtifactStore store,
    ScenarioLoader loader, ProbeV2Resolver resolver, TimeProvider clock)
{
    internal async Task<ProbeV2Publication> ExecuteAsync(CancellationToken cancellationToken)
    {
        int files = 0; long total = 0;
        async Task<byte[]?> Read(Func<CancellationToken,Task<byte[]?>> read, int maximum)
        {
            if (++files > options.JudgeLimits.MaxInputFiles) throw new InputLimitExceededException("v2_input_files");
            using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.JudgeLimits.IoSeconds),clock);
            using var linked = CancellationTokenSource.CreateLinkedTokenSource(deadline.Token,cancellationToken);
            byte[]? bytes = await read(linked.Token).WaitAsync(linked.Token).ConfigureAwait(false);
            if (bytes is not null)
            {
                total = checked(total + bytes.Length);
                if (bytes.Length > maximum || total > options.JudgeLimits.MaxTotalInputBytes) throw new InputLimitExceededException("v2_input_bytes");
            }
            return bytes;
        }
        async Task<T?> Local<T>(string path,int maximum,List<string> problems,Action<byte[]>? raw = null) where T : class
        {
            try
            {
                byte[]? bytes = await Read(ct => inputs.ReadAsync(path,maximum,ct),maximum).ConfigureAwait(false);
                if (bytes is null) { problems.Add("v2_completion"); return null; }
                T value = ProbeV2Wire.Read<T>(bytes,maximum); raw?.Invoke(bytes); return value;
            }
            catch (Exception exception) when (Recoverable(exception,cancellationToken))
            {
                problems.Add(exception is InputLimitExceededException ? "v2_capture_limit" : exception is FormatException or System.Text.Json.JsonException ? "v2_wire" : "v2_completion");
                return null;
            }
        }
        var evidence = new Dictionary<(string Configuration,string Stage),ProbeV2Evidence>();
        foreach (var key in ProbeV2Matrix.Dependencies(options.ScenarioId,options.ConfigurationId))
        {
            string root = Path.Combine(options.InputRoot,ProbeV2Matrix.Job(options.RunId,options.ScenarioId,key.Configuration,key.Stage));
            var problems = new List<string>(); string? hash = null;
            var registration = await Local<ProbeV2Registration>(Path.Combine(root,"registration.json"),options.Limits.MaxRegistrationBytes,problems).ConfigureAwait(false);
            var capture = await Local<ProbeV2CaptureFile>(Path.Combine(root,"capture.json"),options.Limits.MaxCaptureBytes,problems,bytes => hash = Convert.ToHexStringLower(SHA256.HashData(bytes))).ConfigureAwait(false);
            var pod = await Local<ProbeV2Pod>(Path.Combine(root,"pod.json"),options.Limits.MaxPodBytes,problems).ConfigureAwait(false);
            evidence.Add(key,new(key.Configuration,key.Stage,registration,capture,pod,hash,problems.Distinct(StringComparer.Ordinal).ToArray()));
        }
        var scopeProblems = new List<string>();
        var scope = await Local<ProbeV2Scope>(Path.Combine(options.InputRoot,"scope","role-scope.json"),options.JudgeLimits.MaxRoleScopeBytes,scopeProblems).ConfigureAwait(false);
        var accessProblems = new List<string>();
        ProbeV2AccessEnvelope? access = null;
        if (options.RunKind == "batch" && options.ScenarioId == "F06")
            access = await Local<ProbeV2AccessEnvelope>(Path.Combine(options.InputRoot,"access","access-check.json"),options.JudgeLimits.MaxRoleScopeBytes,accessProblems).ConfigureAwait(false);
        LoadedScenario scenario = await loader.LoadAsync(options.ScenarioId,cancellationToken).ConfigureAwait(false);
        if (scenario.Definition.ProbeV2 is null) throw new InvalidOperationException("v2_declaration_required");
        byte[]? connection = null;
        if (SingleActionConfigurationJudgement.V2NeedsConnection(options.ScenarioId))
        {
            string path = Path.Combine(options.InputRoot,ProbeV2Matrix.Job(options.RunId,options.ScenarioId,options.ConfigurationId,"action"),"connection.json");
            // The judgement treats an unreadable or oversized record as missing.
            try { connection = await Read(ct => inputs.ReadAsync(path,65536,ct),65536).ConfigureAwait(false); }
            catch (Exception exception) when (Recoverable(exception,cancellationToken)) { connection = null; }
        }
        var slots = new Dictionary<(string Configuration,string Stage),ProbeV2RepeatProjection[]>();
        foreach (var (key,value) in evidence)
        {
            string[] global = SingleActionConfigurationJudgement.V2EvidenceProblems(options,value);
            bool shape = value.Capture is not null && value.Capture.Repeats.Count == 5 && value.Capture.Repeats.Select(x => x.Repeat).SequenceEqual(Enumerable.Range(1,5));
            if (!shape)
            {
                string[] failed = global.Concat([value.Capture is null ? "v2_completion" : "v2_wire"]).Distinct(StringComparer.Ordinal).ToArray();
                slots.Add(key,Enumerable.Range(1,5).Select(ordinal => new ProbeV2RepeatProjection(ordinal,
                    failed.Any(x => x is "v2_wire" or "v2_identity") ? "invalid" : "incomplete",failed,null,null,null,new(null,null,null,null,null),null,null,null,[],[])).ToArray());
                continue;
            }
            var projections = new List<ProbeV2RepeatProjection>();
            foreach (var repeat in value.Capture!.Repeats)
            {
                var matrix = ProbeV2Matrix.For(options.ScenarioId,key.Configuration,key.Stage);
                IReadOnlyDictionary<string,string> settings = new Dictionary<string,string>(StringComparer.Ordinal); IEnumerable<string> omissions = [];
                if (repeat.Admission == "required" && repeat.ClientId is not null)
                {
                    var resolved = resolver.Resolve(scenario,repeat.ClientId,key.Configuration,matrix.Role);
                    var expected = resolved.Settings.ToDictionary(x => x.Key,x => x.Value.Value,StringComparer.Ordinal);
                    // Not a resolved setting: the A06 client adds it, and the value here is the judge's own.
                    if (matrix.ReconnectBackoffMs is int backoff) expected["reconnect.backoff.ms"] = backoff.ToString(CultureInfo.InvariantCulture);
                    settings = SingleActionConfigurationJudgement.V2ExpectedSettings(matrix,expected);
                    omissions = resolved.Omissions.Select(x => x.Key).Concat(resolved.ScenarioOmissions.IsDefault ? [] : resolved.ScenarioOmissions.Select(x => x.Key));
                }
                var projection = SingleActionRepeatJudgement.JudgeV2Slot(options,value,repeat,settings,omissions);
                var reasons = projection.Reasons.Concat(global).ToList();
                bool invalid = projection.Status == "invalid" || global.Any(x => x is "v2_identity" or "v2_wire");
                if (!ProbeV2Wire.ValidDropCount(repeat, options.Limits.MaxClientErrors))
                {
                    reasons.Add("v2_wire");
                    invalid = true;
                }
                long dropped = repeat.ClientErrorsDropped ?? 0;
                if (dropped > 0 && repeat.Result == "no_outcome")
                {
                    reasons.Add("v2_terminal");
                    invalid = true;
                }
                // A disagreement in otherwise readable totals must preserve a measured security finding.
                if (ProbeV2ErrorTotals.Defective(options.ScenarioId, key.Stage, repeat) ||
                    repeat.ClientErrorTotals is { } totals && totals.Sum(entry => (long)entry.Count) - repeat.ClientErrors.Count != dropped)
                {
                    reasons.Add(ProbeV2ErrorTotals.Reason);
                    invalid = true;
                }
                if (dropped > 0 && options.ScenarioId == "A05" && key.Stage == "action" && repeat.Admission == "required")
                    reasons.Add("v2_client_error_limit");
                string status = invalid ? "invalid" : reasons.Count == 0 ? "complete_valid" : "incomplete";
                // Preserve the diagnostic mapping for older captures without changing their status.
                if (repeat.Diagnostics.Any(x => x.StartsWith("capture_rejected:MaxClientErrors:",StringComparison.Ordinal)))
                    reasons.Add("v2_client_error_limit");
                projections.Add(projection with { Reasons = reasons.Distinct(StringComparer.Ordinal).ToArray(), Status = status });
            }
            slots.Add(key,projections.ToArray());
        }
        var previous = new Dictionary<string,ProbeV2Candidate>(StringComparer.Ordinal);
        bool previousLimited = false;
        string[] configurations = ProbeV2Matrix.Configurations(options.ScenarioId);
        if (configurations.Last() == options.ConfigurationId)
        {
            foreach (string configuration in configurations.TakeWhile(x => x != options.ConfigurationId))
            {
                try
                {
                    string previousPrefix = ProbeV2Matrix.Prefix(options.RunId,options.ScenarioId,configuration);
                    byte[]? candidateBytes = await Read(ct => store.ReadBoundedAsync(previousPrefix + "candidate.json",options.JudgeLimits.MaxCandidateBytes,ct),options.JudgeLimits.MaxCandidateBytes).ConfigureAwait(false);
                    byte[]? receiptBytes = await Read(ct => store.ReadBoundedAsync(previousPrefix + "judge-completion.json",options.JudgeLimits.MaxJudgeReceiptBytes,ct),options.JudgeLimits.MaxJudgeReceiptBytes).ConfigureAwait(false);
                    var candidate = candidateBytes is null ? null : ProbeV2Wire.Read<ProbeV2Candidate>(candidateBytes,options.JudgeLimits.MaxCandidateBytes);
                    var receipt = receiptBytes is null ? null : ProbeV2Wire.Read<ProbeV2JudgeReceipt>(receiptBytes,options.JudgeLimits.MaxJudgeReceiptBytes);
                    if (SingleActionConfigurationJudgement.V2Published(options,configuration,candidate,receipt,candidateBytes,
                        options.RunKind == "batch" && options.ScenarioId == "F06" ? SingleActionConfigurationJudgement.V2AccessEvidence(options,scope,access).AuditHash : null)) previous.Add(configuration,candidate!);
                }
                catch (Exception exception) when (Recoverable(exception,cancellationToken)) { previousLimited |= exception is InputLimitExceededException; }
            }
        }
        var result = SingleActionConfigurationJudgement.V2Candidate(options,evidence,slots,scope,previous,access,connection);
        if (options.RunKind == "batch")
        {
            string[] inputProblems = scopeProblems.Concat(accessProblems).Distinct(StringComparer.Ordinal).ToArray();
            if (inputProblems.Length > 0)
            {
                var repeats = result.Repeats.Select(row => row with
                {
                    Status = row.Status == "invalid" || inputProblems.Any(x => x is "v2_wire" or "v2_identity") ? "invalid" : "incomplete",
                    Reasons = row.Reasons.Concat(inputProblems).Distinct(StringComparer.Ordinal).ToArray()
                }).ToArray();
                result = result with { Repeats = repeats,Status = repeats.Any(row => row.Status == "invalid") ? "invalid" : "incomplete",Deterministic = null,OutcomeClass = null,
                    Diagnostics = result.Diagnostics.Concat(inputProblems).Distinct(StringComparer.Ordinal).ToArray(),
                    ItemAssessment = result.ItemAssessment is null ? null : result.ItemAssessment with { Verdict = null,Reason = result.SecurityFinding ? "security_finding_requires_hari" : "incomplete_configuration" } };
            }
            if (previousLimited)
                result = result with { Diagnostics = [..result.Diagnostics,"v2_capture_limit"],
                    ItemAssessment = result.ItemAssessment is null ? null : result.ItemAssessment with { Verdict = null,Reason = result.SecurityFinding ? "security_finding_requires_hari" : "incomplete_configuration" } };
        }
        if (options.RunKind == "smoke" && scopeProblems.Contains("v2_wire",StringComparer.Ordinal)) result = result with { Status = "invalid",Deterministic = null,OutcomeClass = null,Diagnostics = [..result.Diagnostics,"v2_wire"] };
        if (options.RunKind == "smoke" && (previousLimited || scopeProblems.Contains("v2_capture_limit",StringComparer.Ordinal)))
            result = result with { Status = result.Status == "invalid" ? "invalid" : "incomplete",Deterministic = null,OutcomeClass = null,Diagnostics = [..result.Diagnostics,"v2_capture_limit"] };
        byte[] output = ProbeV2Wire.Write(result,options.JudgeLimits.MaxCandidateBytes);
        string name = ProbeV2Matrix.Prefix(options.RunId,options.ScenarioId,options.ConfigurationId) + "candidate.json";
        using var publicationDeadline = new CancellationTokenSource(TimeSpan.FromSeconds(options.JudgeLimits.IoSeconds),clock);
        using var publicationToken = CancellationTokenSource.CreateLinkedTokenSource(publicationDeadline.Token,cancellationToken);
        await store.CreateAsync(name,output,publicationToken.Token).WaitAsync(publicationToken.Token).ConfigureAwait(false);
        return new(name,Convert.ToHexStringLower(SHA256.HashData(output)));
    }
    private static bool Recoverable(Exception exception,CancellationToken cancellationToken) => exception is FormatException or System.Text.Json.JsonException or IOException or InputLimitExceededException or TimeoutException ||
        exception is OperationCanceledException && !cancellationToken.IsCancellationRequested;
}
