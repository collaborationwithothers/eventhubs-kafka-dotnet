using System.Buffers;
using System.Text.Json;

namespace Parchwell.LoadGen.ProducerSubject;

/// <summary>The keys that name one producer subject pod, in the one order every record uses.</summary>
internal static class ProducerSubjectIdentity
{
    /// <summary>Writes <c>run_id</c> to <c>source_commit</c>, with an optional extra key before the commit.</summary>
    internal static void WriteKeys(Utf8JsonWriter json, ProducerSubjectOptions options, (string Name, string Value)? beforeCommit = null)
    {
        json.WriteString("run_id", options.RunId);
        json.WriteString("scenario_id", options.ScenarioId);
        json.WriteString("configuration_id", options.ConfigurationId);
        json.WriteString("phase", options.Phase);
        json.WriteNumber("repeat", options.Repeat);
        json.WriteString("job_name", options.JobName);
        json.WriteString("pod_name", options.PodName);
        json.WriteString("pod_uid", options.PodUid);
        if (beforeCommit is { } extra) json.WriteString(extra.Name, extra.Value);
        json.WriteString("source_commit", options.SourceCommit);
    }

    /// <summary>Forms one published object: <c>schema_version</c> 1, the identity keys, then <paramref name="rest"/>.</summary>
    internal static byte[] Document(ProducerSubjectOptions options, Action<Utf8JsonWriter> rest)
    {
        var buffer = new ArrayBufferWriter<byte>();
        using (var json = new Utf8JsonWriter(buffer))
        {
            json.WriteStartObject();
            json.WriteNumber("schema_version", 1);
            WriteKeys(json, options);
            rest(json);
            json.WriteEndObject();
        }
        return buffer.WrittenSpan.ToArray();
    }
}
