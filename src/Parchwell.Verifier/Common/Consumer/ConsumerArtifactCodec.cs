using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Parchwell.Verifier.Common.Consumer;

internal static class ConsumerArtifactCodec
{
    private static readonly JsonSerializerOptions SnapshotOptions = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };
    internal static ConsumerRegistration ReadRegistration(ReadOnlyMemory<byte> bytes)
    {
        using JsonDocument doc = Document(bytes, 65536); JsonElement x = doc.RootElement;
        // shutdown_mode is a stop scenario's (C18, C02, C06, C07 or C09), and only a registration of one may carry it; elsewhere it is a closed-shape violation.
        // C04, K02, K03 and K04 may also carry the key so that the reader can name it consumer_record_invalid, as the plans set (c04-run 3D.3; k02-run 3D.2 R2; k03-run 3D.2 R2; k04-run 3C.2).
        bool stopScenario = x.ValueKind == JsonValueKind.Object && x.TryGetProperty("scenario_id", out JsonElement scenarioElement) && scenarioElement.ValueKind == JsonValueKind.String && (IsStopScenario(scenarioElement.GetString()) || ConsumerPlanValidation.IsRebalanceScenario(scenarioElement.GetString()) || ConsumerPlanValidation.IsCpuScenario(scenarioElement.GetString()) || ConsumerPlanValidation.IsMemoryScenario(scenarioElement.GetString()) || ConsumerPlanValidation.IsDnsScenario(scenarioElement.GetString()));
        // K02 adds the six runtime values its member read before it built its consumer (ADR-022 Amendment 3, "Resource rows"); K03 shares only the three cgroup keys, so a registration with a key its scenario does not add fails the closed shape.
        bool cpuScenario = x.ValueKind == JsonValueKind.Object && x.TryGetProperty("scenario_id", out JsonElement cpuElement) && cpuElement.ValueKind == JsonValueKind.String && ConsumerPlanValidation.IsCpuScenario(cpuElement.GetString());
        // K03 adds the five values its member read from its cgroup and garbage collector before it built its consumer (plan k03-run of issue 946, 3D.2 R1): the three cgroup keys K02 also carries, and the two collector keys.
        bool memoryScenario = x.ValueKind == JsonValueKind.Object && x.TryGetProperty("scenario_id", out JsonElement memoryElement) && memoryElement.ValueKind == JsonValueKind.String && ConsumerPlanValidation.IsMemoryScenario(memoryElement.GetString());
        // K04 adds the three cgroup keys and the three counts from resolv.conf (plan k04-run of issue 1023, 3C.2).
        bool dnsScenario = x.ValueKind == JsonValueKind.Object && x.TryGetProperty("scenario_id", out JsonElement dnsElement) && dnsElement.ValueKind == JsonValueKind.String && ConsumerPlanValidation.IsDnsScenario(dnsElement.GetString());
        bool hasMode = stopScenario && x.TryGetProperty("shutdown_mode", out _);
        Shape(x, "schema_version kind run_id scenario_id configuration_id phase repeat_number role instance_id job_name pod_name pod_uid node_name source_commit group_id effective_settings registered_utc" + (hasMode ? " shutdown_mode" : "") + (cpuScenario ? " cgroup_v2 cpu_max memory_max processor_count thread_pool_min_worker_threads thread_pool_max_worker_threads" : "") + (memoryScenario ? " cgroup_v2 cpu_max memory_max server_gc gc_total_available_memory_bytes" : "") + (dnsScenario ? " cgroup_v2 cpu_max memory_max resolv_ndots resolv_search_count resolv_nameserver_count" : ""));
        Version(x, "consumer_registration"); string role = Role(x, AdmitsZombie(x));
        JsonElement settings = x.GetProperty("effective_settings"); Require(settings.ValueKind == JsonValueKind.Object);
        var map = new Dictionary<string,string>(StringComparer.Ordinal); string? previous = null;
        foreach (JsonProperty p in settings.EnumerateObject()) { Require(previous is null || StringComparer.Ordinal.Compare(previous,p.Name)<0); map.Add(p.Name, String(p.Value)); previous = p.Name; }
        return new(S(x,"run_id"),S(x,"scenario_id"),S(x,"configuration_id"),S(x,"phase"),Int(x,"repeat_number"),role,S(x,"instance_id"),S(x,"job_name"),S(x,"pod_name"),S(x,"pod_uid"),S(x,"node_name"),S(x,"source_commit"),S(x,"group_id"),map,Time(x,"registered_utc"),hasMode?S(x,"shutdown_mode"):null,
            cpuScenario||memoryScenario||dnsScenario?Bool(x,"cgroup_v2"):null,cpuScenario||memoryScenario||dnsScenario?NullableString(x,"cpu_max"):null,cpuScenario||memoryScenario||dnsScenario?NullableString(x,"memory_max"):null,
            cpuScenario?PositiveInt(x,"processor_count"):null,cpuScenario?PositiveInt(x,"thread_pool_min_worker_threads"):null,cpuScenario?PositiveInt(x,"thread_pool_max_worker_threads"):null,
            memoryScenario?Bool(x,"server_gc"):null,memoryScenario?NonnegativeLong(x,"gc_total_available_memory_bytes"):null,
            dnsScenario?NullableNonnegativeInt(x,"resolv_ndots"):null,dnsScenario?NullableNonnegativeInt(x,"resolv_search_count"):null,dnsScenario?NullableNonnegativeInt(x,"resolv_nameserver_count"):null);
    }
    private const int MaximumReasonUnits = 1024;
    /// <summary>True for a scenario whose records may carry the stop rows and a stop receipt: C18, C02, C06, C07 and C09.</summary>
    internal static bool IsStopScenario(string? scenarioId) => ConsumerPlanValidation.IsStopScenario(scenarioId);
    internal static ConsumerStopReceipt ReadStopReceipt(ReadOnlyMemory<byte> bytes)
    {
        using JsonDocument doc=Document(bytes,65536);JsonElement x=doc.RootElement;
        Shape(x,"schema_version kind run_id scenario_id configuration_id phase repeat_number role instance_id job_name pod_uid source_commit rows record_blobs messages_processed stop_observed_utc shutdown_mode shutdown_started_utc shutdown_ended_utc shutdown_outcome receipt_written_utc");Version(x,"consumer_stop_receipt");
        long rows=Long(x,"rows"),processed=Long(x,"messages_processed");int blobs=Int(x,"record_blobs");Require(rows>=0&&processed>=0&&blobs>=0);
        string outcome=S(x,"shutdown_outcome");Require(outcome is "ok" or "failed" or "timed_out");
        return new(S(x,"run_id"),S(x,"scenario_id"),S(x,"configuration_id"),S(x,"phase"),Int(x,"repeat_number"),Role(x),S(x,"instance_id"),S(x,"job_name"),S(x,"pod_uid"),S(x,"source_commit"),rows,blobs,processed,Time(x,"stop_observed_utc"),S(x,"shutdown_mode"),Time(x,"shutdown_started_utc"),Time(x,"shutdown_ended_utc"),outcome,Time(x,"receipt_written_utc"));
    }
    internal static ConsumerCompletion ReadCompletion(ReadOnlyMemory<byte> bytes)
    {
        using JsonDocument doc = Document(bytes,65536); JsonElement x=doc.RootElement;
        Shape(x,"schema_version kind run_id scenario_id configuration_id phase repeat_number role instance_id job_name pod_uid source_commit rows record_blobs messages_processed closed_utc"); Version(x,"consumer_completion");
        long rows=Long(x,"rows"), processed=Long(x,"messages_processed");int blobs=Int(x,"record_blobs");Require(rows>=0&&processed>=0&&blobs>=0);
        return new(S(x,"run_id"),S(x,"scenario_id"),S(x,"configuration_id"),S(x,"phase"),Int(x,"repeat_number"),Role(x,AdmitsZombie(x)),S(x,"instance_id"),S(x,"job_name"),S(x,"pod_uid"),S(x,"source_commit"),rows,blobs,processed,Time(x,"closed_utc"));
    }
    /// <summary>
    /// The receipt a C14 C1 subject instance writes in place of the completion receipt when a fatal error ends it (ADR-022 Amendment 2, "Fenced ending"; plan c14-run 3A.4 F5): the completion receipt's
    /// keys with its own kind and without <c>closed_utc</c>, then the fatal error's code, reason and time and the time the receipt was written.
    /// </summary>
    internal static ConsumerFencedReceipt ReadFencedReceipt(ReadOnlyMemory<byte> bytes)
    {
        using JsonDocument doc=Document(bytes,65536);JsonElement x=doc.RootElement;
        Shape(x,"schema_version kind run_id scenario_id configuration_id phase repeat_number role instance_id job_name pod_uid source_commit rows record_blobs messages_processed error_code error_reason fatal_utc receipt_written_utc");Version(x,"consumer_fenced_receipt");
        long rows=Long(x,"rows"),processed=Long(x,"messages_processed");int blobs=Int(x,"record_blobs");Require(rows>=0&&processed>=0&&blobs>=0);
        string reason=S(x,"error_reason");Require(reason.Length<=MaximumReasonUnits);
        return new(S(x,"run_id"),S(x,"scenario_id"),S(x,"configuration_id"),S(x,"phase"),Int(x,"repeat_number"),Role(x,AdmitsZombie(x)),S(x,"instance_id"),S(x,"job_name"),S(x,"pod_uid"),S(x,"source_commit"),rows,blobs,processed,Int(x,"error_code"),reason,Time(x,"fatal_utc"),Time(x,"receipt_written_utc"));
    }
    /// <summary><paramref name="errorRows"/> admits <c>consumer_error</c> rows without the stop rows: C04 records errors and has no stop.</summary>
    internal static ConsumerRow ReadRow(ReadOnlyMemory<byte> bytes,bool stopRows=false,bool errorRows=false,bool zombieRows=false,bool cpuRows=false,bool memoryRows=false,bool dnsRows=false,bool commitRows=false)
    {
        Require(bytes.Length+1<=ConsumerRecordLimits.MaximumRowBytes); using JsonDocument doc=Document(bytes,ConsumerRecordLimits.MaximumRowBytes-1);JsonElement x=doc.RootElement;
        string kind=S(x,"kind"), instance=S(x,"instance_id");long seq=Long(x,"row_sequence");Require(seq>=0);Version(x,kind);
        const string common="schema_version kind instance_id row_sequence ";
        switch(kind)
        {
            case "processed":
                Shape(x,common+"topic partition offset producer_instance_id attempt_id key sequence slow processing_started_utc processing_ended_utc");Require(S(x,"topic")=="document-events");
                return new(kind,instance,seq,Time(x,"processing_ended_utc"),NonnegativeInt(x,"partition"),NonnegativeLong(x,"offset"),NullableString(x,"producer_instance_id"),NullableString(x,"attempt_id"),NullableString(x,"key"),NullableLong(x,"sequence"),Bool(x,"slow"),Time(x,"processing_started_utc"));
            case "partition_event":
                Shape(x,common+"event partitions event_utc");string ev=S(x,"event");Require(ev is "assigned" or "revoked" or "lost");
                JsonElement parts=x.GetProperty("partitions");Require(parts.ValueKind==JsonValueKind.Array);int[] partitions=parts.EnumerateArray().Select(IntValue).ToArray();Require(partitions.All(p=>p>=0)&&partitions.SequenceEqual(partitions.Distinct().Order()));
                return new(kind,instance,seq,Time(x,"event_utc"),Event:ev,Partitions:partitions);
            case "kill_intent":
                Shape(x,common+"partition offset event_utc");return new(kind,instance,seq,Time(x,"event_utc"),NonnegativeInt(x,"partition"),NonnegativeLong(x,"offset"));
            case "commit":
                // A C09 member's explicit commit row also carries the call's start and end, and submits one entry as an object (ADR-022 Amendment 4, "Record").
                bool timed=commitRows&&S(x,"source")=="explicit";
                Shape(x,common+"source outcome error_code error_reason submitted offsets event_utc"+(timed?" commit_started_utc commit_ended_utc":""));string source=S(x,"source"),outcome=S(x,"outcome");int error=Int(x,"error_code");string? reason=NullableString(x,"error_reason");Require(error==0||reason is not null);
                IReadOnlyList<ConsumerCommitOffset>? submitted=timed?[Entry(x.GetProperty("submitted"),false)]:x.GetProperty("submitted").ValueKind==JsonValueKind.Null?null:Offsets(x.GetProperty("submitted"),false);ConsumerCommitOffset[] offsets=Offsets(x.GetProperty("offsets"),true);
                Require(source is "callback" or "explicit");Require(outcome is "callback" or "returned" or "partition_exception" or "request_exception");
                Require(source=="callback"?outcome=="callback"&&submitted is null:outcome!="callback"&&submitted is not null);
                Require(outcome!="returned"||(error==0&&offsets.All(p=>p.ErrorCode==0)&&submitted!.SequenceEqual(offsets)));
                Require(outcome!="partition_exception"||error==0);Require(outcome!="request_exception"||(error!=0&&offsets.Length==0));
                // An end before its start is read here: the judgement names that case itself (ADR-022 Amendment 4, "Invalid run").
                return new(kind,instance,seq,Time(x,"event_utc"),Source:source,Outcome:outcome,ErrorCode:error,ErrorReason:reason,Submitted:submitted,Offsets:offsets,
                    CommitStartedUtc:timed?Time(x,"commit_started_utc"):null,CommitEndedUtc:timed?Time(x,"commit_ended_utc"):null);
            case "commit_statistics" when commitRows:
                // One librdkafka statistics callback of a C09 member (ADR-022 Amendment 4, "Commit-statistics rows"): null stays null, never 0.
                Shape(x,common+"report_time offset_commit_requests throttle_max_ms throttle_count event_utc");
                return new(kind,instance,seq,Time(x,"event_utc"),ReportTime:NullableNonnegativeLong(x,"report_time"),OffsetCommitRequests:NullableNonnegativeLong(x,"offset_commit_requests"),
                    ThrottleMaxMs:NullableNonnegativeLong(x,"throttle_max_ms"),ThrottleCount:NullableNonnegativeLong(x,"throttle_count"));
            case "stop_observed" when stopRows:
                Shape(x,common+"event_utc");return new(kind,instance,seq,Time(x,"event_utc"));
            case "consumer_error" when stopRows||errorRows:
                Shape(x,common+"source error_code is_fatal reason event_utc");string errorSource=S(x,"source");Require(errorSource is "consume" or "error_handler");
                string errorText=S(x,"reason");Require(errorText.Length<=MaximumReasonUnits);
                return new(kind,instance,seq,Time(x,"event_utc"),Source:errorSource,ErrorCode:Int(x,"error_code"),ErrorReason:errorText,IsFatal:Bool(x,"is_fatal"));
            case "resource" when cpuRows:
                // The keys of the member's resource row (ADR-022 Amendment 3, "Resource rows"): each counter is a nonnegative integer or null.
                Shape(x,common+"usage_usec nr_periods nr_throttled throttled_usec event_utc");
                return new(kind,instance,seq,Time(x,"event_utc"),UsageUsec:NullableNonnegativeLong(x,"usage_usec"),NrPeriods:NullableNonnegativeLong(x,"nr_periods"),NrThrottled:NullableNonnegativeLong(x,"nr_throttled"),ThrottledUsec:NullableNonnegativeLong(x,"throttled_usec"));
            case "resource" when memoryRows:
                // The keys of the K03 member's memory resource row (plan k03-run of issue 946, 3D.2 R2): each cgroup value is a nonnegative integer or null, each garbage collector value a nonnegative integer.
                Shape(x,common+"memory_current memory_peak memory_events_max memory_events_oom memory_events_oom_kill gc_total_memory_bytes gc_heap_size_bytes gc_committed_bytes event_utc");
                return new(kind,instance,seq,Time(x,"event_utc"),MemoryCurrent:NullableNonnegativeLong(x,"memory_current"),MemoryPeak:NullableNonnegativeLong(x,"memory_peak"),MemoryEventsMax:NullableNonnegativeLong(x,"memory_events_max"),
                    MemoryEventsOom:NullableNonnegativeLong(x,"memory_events_oom"),MemoryEventsOomKill:NullableNonnegativeLong(x,"memory_events_oom_kill"),
                    GcTotalMemoryBytes:NonnegativeLong(x,"gc_total_memory_bytes"),GcHeapSizeBytes:NonnegativeLong(x,"gc_heap_size_bytes"),GcCommittedBytes:NonnegativeLong(x,"gc_committed_bytes"));
            case "statistics" when cpuRows:
                // The seven consumer group fields of one librdkafka statistics callback (plan k02-run of issue 922, 3A.3), each of its type or null.
                Shape(x,common+"cgrp_state cgrp_join_state cgrp_stateage_ms cgrp_rebalance_cnt cgrp_rebalance_age_ms cgrp_rebalance_reason cgrp_assignment_size event_utc");
                NullableString(x,"cgrp_state");NullableString(x,"cgrp_join_state");NullableLong(x,"cgrp_stateage_ms");NullableLong(x,"cgrp_rebalance_age_ms");NullableLong(x,"cgrp_assignment_size");
                string? rebalanceReason=NullableString(x,"cgrp_rebalance_reason");Require(rebalanceReason is null||rebalanceReason.Length<=MaximumReasonUnits);
                return new(kind,instance,seq,Time(x,"event_utc"),RebalanceCount:NullableLong(x,"cgrp_rebalance_cnt"),RebalanceReason:rebalanceReason);
            case "zombie_consumed" when zombieRows:
                Shape(x,common+"partition offset event_utc");return new(kind,instance,seq,Time(x,"event_utc"),NonnegativeInt(x,"partition"),NonnegativeLong(x,"offset"));
            case "pause" when dnsRows:
                Shape(x,common+"event pause_number event_utc");string pause=S(x,"event");Require(pause is "started" or "ended");
                return new(kind,instance,seq,Time(x,"event_utc"),Event:pause,PauseNumber:PositiveInt(x,"pause_number"));
            case "connections" when dnsRows:
                // One item per broker handle of one librdkafka statistics callback (plan k04-dns-smoke 3A.5).
                Shape(x,common+"brokers event_utc");JsonElement brokers=x.GetProperty("brokers");Require(brokers.ValueKind==JsonValueKind.Array);
                return new(kind,instance,seq,Time(x,"event_utc"),Brokers:brokers.EnumerateArray().Select(Broker).ToArray());
            case "window_ended" when dnsRows:
                Shape(x,common+"event_utc");return new(kind,instance,seq,Time(x,"event_utc"));
            default: throw new FormatException("consumer_row_kind");
        }
    }
    private static ConsumerBrokerStats Broker(JsonElement b)
    {
        Shape(b,"source node_id state connects disconnects txidle_us rxidle_us");
        return new(NullableString(b,"source"),NullableLong(b,"node_id"),NullableString(b,"state"),NullableLong(b,"connects"),NullableLong(b,"disconnects"),NullableLong(b,"txidle_us"),NullableLong(b,"rxidle_us"));
    }
    internal static ConsumerStartSnapshot ReadSnapshot(ReadOnlyMemory<byte> bytes)
    {
        using JsonDocument doc=Document(bytes,int.MaxValue);JsonElement x=doc.RootElement;Shape(x,"schema_version kind group_id first_read_started_utc second_read_ended_utc members");Version(x,"consumer_start_snapshot");
        JsonElement array=x.GetProperty("members");Require(array.ValueKind==JsonValueKind.Array);var members=new List<ConsumerSnapshotMember>();
        foreach(JsonElement m in array.EnumerateArray()){Shape(m,"instance_id role first_read_last_row_sequence second_read_last_row_sequence");long a=Long(m,"first_read_last_row_sequence"),b=Long(m,"second_read_last_row_sequence");Require(a>=-1&&b>=a);members.Add(new(S(m,"instance_id"),Role(m,true),a,b));}
        Require(members.Select(m=>m.InstanceId).SequenceEqual(members.Select(m=>m.InstanceId).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal)));
        return new(S(x,"group_id"),Time(x,"first_read_started_utc"),Time(x,"second_read_ended_utc"),members);
    }
    internal static byte[] WriteSnapshot(ConsumerStartSnapshot value) => JsonSerializer.SerializeToUtf8Bytes(new {
        schema_version=1,kind="consumer_start_snapshot",group_id=value.GroupId,first_read_started_utc=Stamp(value.FirstReadStartedUtc),second_read_ended_utc=Stamp(value.SecondReadEndedUtc),members=value.Members.OrderBy(m=>m.InstanceId,StringComparer.Ordinal)},SnapshotOptions);
    private static string Stamp(DateTimeOffset time)=>time.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'",CultureInfo.InvariantCulture);
    private static JsonDocument Document(ReadOnlyMemory<byte> bytes,int maximum)
    {
        Require(bytes.Length<=maximum);
        try { _=new UTF8Encoding(false,true).GetString(bytes.Span);JsonDocument doc=JsonDocument.Parse(bytes);ValidateUnique(doc.RootElement);return doc; }
        catch(Exception e) when(e is JsonException or DecoderFallbackException){throw new FormatException("consumer_json",e);}
    }
    private static void ValidateUnique(JsonElement x){if(x.ValueKind==JsonValueKind.Object){var names=new HashSet<string>(StringComparer.Ordinal);foreach(JsonProperty p in x.EnumerateObject()){Require(names.Add(p.Name));ValidateUnique(p.Value);}}else if(x.ValueKind==JsonValueKind.Array)foreach(JsonElement v in x.EnumerateArray())ValidateUnique(v);}
    private static void Shape(JsonElement x,string fields){Require(x.ValueKind==JsonValueKind.Object);string[] names=fields.Split(' ',StringSplitOptions.RemoveEmptyEntries);Require(x.EnumerateObject().Select(p=>p.Name).Order(StringComparer.Ordinal).SequenceEqual(names.Order(StringComparer.Ordinal)));}
    private static ConsumerCommitOffset[] Offsets(JsonElement x,bool error){Require(x.ValueKind==JsonValueKind.Array);return x.EnumerateArray().Select(p=>Entry(p,error)).ToArray();}
    private static ConsumerCommitOffset Entry(JsonElement p,bool error){Shape(p,error?"topic partition offset error_code":"topic partition offset");return new(S(p,"topic"),NonnegativeInt(p,"partition"),Long(p,"offset"),error?Int(p,"error_code"):0);}
    private static void Version(JsonElement x,string kind){Require(Int(x,"schema_version")==1&&S(x,"kind")==kind);}
    private static string Role(JsonElement x,bool zombie=false){string role=S(x,"role");Require(role is "subject" or "witness"||zombie&&role=="zombie");return role;}
    /// <summary>True when the document's own scenario and configuration admit the role <c>zombie</c>: C14 C0 (plan c14-run 3D.2).</summary>
    private static bool AdmitsZombie(JsonElement x)=>ConsumerPlanValidation.IsZombieScenario(S(x,"scenario_id"),S(x,"configuration_id"));
    private static string S(JsonElement x,string key)=>String(x.GetProperty(key));
    private static string String(JsonElement x){Require(x.ValueKind==JsonValueKind.String);return x.GetString()!;}
    private static string? NullableString(JsonElement x,string key)=>x.GetProperty(key).ValueKind==JsonValueKind.Null?null:S(x,key);
    private static long? NullableLong(JsonElement x,string key)=>x.GetProperty(key).ValueKind==JsonValueKind.Null?null:Long(x,key);
    private static int Int(JsonElement x,string key)=>IntValue(x.GetProperty(key));
    private static int IntValue(JsonElement x){Require(x.ValueKind==JsonValueKind.Number&&x.TryGetInt32(out _));return x.GetInt32();}
    private static long Long(JsonElement x,string key){JsonElement v=x.GetProperty(key);Require(v.ValueKind==JsonValueKind.Number&&v.TryGetInt64(out _));return v.GetInt64();}
    private static int? NullableNonnegativeInt(JsonElement x,string key)=>x.GetProperty(key).ValueKind==JsonValueKind.Null?null:NonnegativeInt(x,key);
    private static int PositiveInt(JsonElement x,string key){int n=Int(x,key);Require(n>=1);return n;}
    private static long? NullableNonnegativeLong(JsonElement x,string key){long? n=NullableLong(x,key);Require(n is null||n>=0);return n;}
    private static int NonnegativeInt(JsonElement x,string key){int n=Int(x,key);Require(n>=0);return n;}
    private static long NonnegativeLong(JsonElement x,string key){long n=Long(x,key);Require(n>=0);return n;}
    private static bool Bool(JsonElement x,string key){JsonElement v=x.GetProperty(key);Require(v.ValueKind is JsonValueKind.True or JsonValueKind.False);return v.GetBoolean();}
    private static DateTimeOffset Time(JsonElement x,string key){string s=S(x,key);Require(s.Length==28&&DateTimeOffset.TryParseExact(s,"yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'",CultureInfo.InvariantCulture,DateTimeStyles.AssumeUniversal,out _));return DateTimeOffset.ParseExact(s,"yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'",CultureInfo.InvariantCulture,DateTimeStyles.AssumeUniversal);}
    private static void Require(bool condition){if(!condition)throw new FormatException("consumer_artifact_invalid");}
}
