using Parchwell.Verifier.VerifyRun.Consumer.Offsets;
using System.Text;
using System.Text.Json;
using Parchwell.Verifier.Common.Consumer;
using Parchwell.Verifier.Common.Results;
using Parchwell.Verifier.VerifyRun.Input;
using Parchwell.Verifier.VerifyRun.Window;

namespace Parchwell.Verifier.VerifyRun.Consumer.Judgement;

internal sealed record ConsumerJudgementRequest(VerifierResultStatus RootStatus, string RunId,string ScenarioId,string ConfigurationId,string Phase,int Repeat,
    string GroupId,ConsumerVerificationPlan Plan,string BootstrapServers,ConsumerArtifacts Artifacts,ConsumerStartSnapshot? Snapshot,
    RunWindow Window,IReadOnlyList<LedgerRow> LedgerRows,IReadOnlyList<ConsumedRecord> ConsumedRecords,DateTimeOffset DeadlineInstant,
    DateTimeOffset? SubjectProcessEndUtc=null,string? SubjectPodUid=null);
internal sealed record ConsumerJudgementResult(VerifierResultStatus Status, JsonElement Consumer, bool ShouldRead);

internal static class ConsumerJudgement
{
    private static readonly JsonSerializerOptions JsonOptions=new(){PropertyNamingPolicy=JsonNamingPolicy.SnakeCaseLower};
    internal static ConsumerJudgementResult Evaluate(ConsumerJudgementRequest request,ConsumerOffsetRead read,bool final=true)
    {
        var invalid=new SortedSet<string>(StringComparer.Ordinal);string? incomplete=null;var diagnostics=request.Artifacts.Diagnostics.ToList();
        ConsumerMember[] members=request.Artifacts.Members.Where(m=>m.Registration is not null).ToArray();
        bool skip=false;bool stopScenario=request.Plan.ShutdownMode is not null;bool twoSubjects=request.Plan.SubjectInstances==2&&!request.Plan.RebalanceWindowMs.HasValue;
        // C07 has C06's two subject instances, but the second is an overlap that starts while the first runs, and a cooperative C1 member's assigned rows add to its holding.
        bool overlapScenario=ConsumerPlanValidation.IsOverlapScenario(request.ScenarioId,request.ConfigurationId);bool cooperative=Cooperative(request.Plan);
        // C14 adds a zombie member in C0, and in C1 a second subject instance, as C07 does, that ends in a fenced receipt when a fatal error ends it (ADR-022 Amendment 2).
        bool zombieScenario=ConsumerPlanValidation.IsZombieScenario(request.ScenarioId,request.ConfigurationId);bool fencedScenario=ConsumerPlanValidation.IsFencedScenario(request.ScenarioId,request.ConfigurationId);
        // C04 has one to three subject instances, each ending at its own kill intent in C0; it has no stop and no successor.
        bool rebalance=request.Plan.RebalanceWindowMs.HasValue;bool severalSubjects=rebalance&&request.Plan.SubjectInstances>1;
        ConsumerMember? first=null,successor=null;ConsumerMember[] instances=[];bool instanceOrderTied=false;
        if(request.RootStatus!=VerifierResultStatus.CompleteValid){invalid.Add("producer_side_not_complete_valid");skip=true;}
        else if(request.Artifacts.Unavailable){incomplete="consumer_record_unavailable";skip=true;}
        // ADR-022 Amendment 2, "Invalid run": a second instance that was never applied makes every later count of members wrong, so no later check runs.
        else if(overlapScenario&&request.Plan.OverlapConfirmed!=true){invalid.Add("consumer_overlap_unconfirmed");skip=true;}
        else
        {
            int zombies=zombieScenario?1:0;int memberCount=rebalance?1+request.Plan.SubjectInstances:twoSubjects?3:2+zombies;
            bool registrationShape=request.Artifacts.RegistrationCount==memberCount&&request.Artifacts.Members.Count==memberCount&&members.Length==memberCount&&members.All(m=>!m.RegistrationInvalid)&&members.Count(m=>m.Registration!.Role=="subject")==memberCount-1-zombies&&members.Count(m=>m.Registration!.Role=="witness")==1&&members.Count(m=>m.Registration!.Role=="zombie")==zombies;
            bool registrationIdentity=members.All(m=>{ConsumerRegistration r=m.Registration!;return r.RunId==request.RunId&&r.ScenarioId==request.ScenarioId&&r.ConfigurationId==request.ConfigurationId&&r.Phase==request.Phase&&r.RepeatNumber==request.Repeat&&r.GroupId==request.GroupId&&r.PodName==r.InstanceId;});
            if(!registrationShape||!registrationIdentity)invalid.Add("consumer_registration_invalid");
            if(!registrationShape||!registrationIdentity)skip=true;
            if(!skip)
            {
                // With two subject instances the first is the one in the start snapshot; the other is the successor (C06) or the overlap instance (C07), which started later.
                if(twoSubjects){first=FirstInstance(request,members);successor=first is null?null:members.Single(m=>m.Registration!.Role=="subject"&&!ReferenceEquals(m,first));}
                // C04 instance 1 is the subject in the start snapshot; instances 2 to S follow in ascending registration time, and two of them registered at the same instant cannot be ordered.
                if(rebalance)
                {
                    ConsumerMember[] subjects=members.Where(m=>m.Registration!.Role=="subject").ToArray();
                    if(!severalSubjects)instances=subjects;
                    else if((first=FirstInstance(request,members)) is not null)
                    {
                        ConsumerMember[] later=members.Where(m=>m.Registration!.Role=="subject"&&!ReferenceEquals(m,first)).OrderBy(m=>m.Registration!.RegisteredUtc).ToArray();
                        instances=[first,..later];
                        instanceOrderTied=later.Select(m=>m.Registration!.RegisteredUtc).Distinct().Count()!=later.Length;
                    }
                }
                var ledgerByIdentity=new Dictionary<(string?,string?),LedgerRow>();
                foreach(LedgerRow row in request.LedgerRows)ledgerByIdentity.TryAdd((row.Identity.InstanceId,row.Attempt.AttemptId),row);
                var consumedIdentities=request.ConsumedRecords.Select(c=>((int?)c.Partition,(long?)c.Offset,c.InstanceId,c.AttemptId)).ToHashSet();
                foreach(ConsumerMember member in members)
                {
                    if(member.RecordInvalid)invalid.Add("consumer_record_invalid");
                    CheckSettings(member);
                    if(request.ScenarioId=="C14")foreach(string reason in C14Judgement.MemberReasons(member,fencedScenario))Add(reason,member);
                    if(request.ScenarioId=="K02")foreach(string field in K02Judgement.MemberMismatches(member,request.Plan)){invalid.Add("consumer_configuration_mismatch");diagnostics.Add(new("consumer_configuration_mismatch",member.Registration!.InstanceId,member.Prefix,Detail:"Field:"+field));}
                    if(request.ScenarioId=="K03")foreach(string field in K03Judgement.MemberMismatches(member,request.Plan)){invalid.Add("consumer_configuration_mismatch");diagnostics.Add(new("consumer_configuration_mismatch",member.Registration!.InstanceId,member.Prefix,Detail:"Field:"+field));}
                    if(request.ScenarioId=="K04")foreach(string field in K04Judgement.MemberMismatches(member,request.Plan)){invalid.Add("consumer_configuration_mismatch");diagnostics.Add(new("consumer_configuration_mismatch",member.Registration!.InstanceId,member.Prefix,Detail:"Field:"+field));}
                    foreach(ConsumerRow row in member.Rows.Where(r=>r.Kind=="processed"))
                    {
                        PartitionWindow? window=request.Window.Partitions.FirstOrDefault(p=>p.Partition==row.Partition);
                        if(window is null||row.Offset<window.Start||row.Offset>=window.End){Add("consumer_processed_outside_window",member,row);continue;}
                        LedgerRow? ledger=row.ProducerInstanceId is null||row.AttemptId is null?null:ledgerByIdentity.GetValueOrDefault((row.ProducerInstanceId,row.AttemptId));
                        if(row.Key is null||row.Sequence is null||ledger is null||ledger.Attempt.Key!=row.Key||ledger.Attempt.Sequence!=row.Sequence||!consumedIdentities.Contains((row.Partition,row.Offset,row.ProducerInstanceId,row.AttemptId)))Add("consumer_processed_unjoined",member,row);
                    }
                    bool subject=member.Registration!.Role=="subject";int kills=member.Rows.Count(r=>r.Kind=="kill_intent");
                    if(request.ScenarioId=="C09")
                    {
                        bool unfinished=C09Judgement.Unfinished(request,member);
                        foreach(ConsumerRow row in C09Judgement.RecordFaults(request,member,unfinished))Add(C09Judgement.RecordInvalidReason,member,row);
                        if(unfinished)continue;// an unfinished commit is a valid ending (ADR-022 Amendment 4, "Unfinished commit at the stop")
                    }
                    if(fencedScenario){if(!C14Judgement.EndingValid(member,subject))Add("consumer_stop_invalid",member);continue;}
                    if(stopScenario)
                    {
                        if(twoSubjects&&subject&&first is null)continue;// which subject is the first instance is not known; the start check below fails
                        if(twoSubjects&&ReferenceEquals(member,successor)){if(!SuccessorEndingValid(member))Add("consumer_successor_invalid",member);continue;}
                        if(!StopEndingValid(member,subject))Add("consumer_stop_invalid",member);
                        else if(subject&&member.StopReceipt is null)incomplete="consumer_stop_receipt_missing";
                        continue;
                    }
                    // K03 only: a subject an out-of-memory kill ended has no completion receipt, and the plan's OOM values say which ending each member must have (ADR-022 Amendment 3, "OOM ending").
                    if(request.ScenarioId=="K03"){if(!K03Judgement.EndingValid(member,subject,request.Plan))Add("consumer_stop_invalid",member);continue;}
                    bool stopped=subject&&request.Plan.KillCount is int n?member.Rows.Count>0&&member.Rows[^1].Kind=="kill_intent"&&kills==1&&member.Completion is null&&member.Rows.Count(r=>r.Kind=="processed")==n-1:kills==0&&member.Completion is not null;
                    if(!stopped)Add("consumer_stop_invalid",member);
                }
                if(request.Plan.SlowMessageMode is not null&&(members.Where(m=>m.Registration!.Role=="subject").Sum(m=>m.Rows.Count(r=>r.Kind=="processed"&&r.Slow))!=1||
                    members.Where(m=>m.Registration!.Role=="witness").Any(m=>m.Rows.Any(r=>r.Kind=="processed"&&r.Slow))))invalid.Add("consumer_slow_message_invalid");
                // The start snapshot holds the witness and the first instance only; in C14 C0 it holds the zombie too, which takes part in "Start order" (three members).
                IReadOnlyList<ConsumerMember> startMembers=severalSubjects?first is null?[]:members.Where(m=>m.Registration!.Role=="witness"||ReferenceEquals(m,first)).ToArray()
                    :!twoSubjects?members:first is null?[]:members.Where(m=>!ReferenceEquals(m,successor)).ToArray();
                if(!ValidStart(request,startMembers,zombieScenario?3:2)||instanceOrderTied)invalid.Add("consumer_start_assignment_invalid");
                foreach(ConsumerMember member in members)
                {
                    ConsumerSnapshotMember? entry=request.Snapshot?.Members.FirstOrDefault(m=>m.InstanceId==member.Registration!.InstanceId);
                    long last=member.Rows.Count>0?member.Rows[^1].RowSequence:-1;
                    if(entry is not null&&last<entry.SecondReadLastRowSequence)
                    {invalid.Add("consumer_record_invalid");diagnostics.Add(new("consumer_record_invalid",member.Registration!.InstanceId,member.Prefix,entry.SecondReadLastRowSequence,Detail:"record ends before start snapshot"));}
                }
                if(final)
                {
                    if(read.Outcome is "kafka_exception" or "partition_exception" or "invalid_response")incomplete="consumer_commit_evidence_unavailable";
                    else if(read.Outcome=="not_attempted"||read.EndedUtc>request.DeadlineInstant)incomplete="consumer_completion_deadline";
                    else if(read.Outcome=="success")
                    {
                        foreach(PartitionWindow partition in request.Window.Partitions)
                        {
                            long[] reported=members.SelectMany(m=>m.Rows).Where(r=>r.Kind=="commit"&&r.ErrorCode==0).SelectMany(r=>r.Offsets??[]).Where(o=>o.Topic==RunWindow.Topic&&o.Partition==partition.Partition&&o.Offset>=0&&o.ErrorCode==0).Select(o=>o.Offset).Distinct().ToArray();
                            long observed=read.Offsets.Single(o=>o.Partition==partition.Partition).Offset;
                            if(observed>=0?!reported.Contains(observed):observed!=-1001||reported.Length!=0)invalid.Add("consumer_commit_record_disagreement");
                            else if(partition.Start<partition.End&&(observed==-1001||observed<partition.End))incomplete="consumer_commit_frontier_short";
                        }
                    }
                }
                bool unresolved=request.ScenarioId=="C09"&&members.Any(m=>C09Judgement.Unfinished(request,m));
                if(unresolved&&final&&invalid.Count==0)incomplete=C09Judgement.UnresolvedReason;
                if(stopScenario&&final&&invalid.Count==0&&!unresolved&&StopBeforeProcessing(first??members.Single(m=>m.Registration!.Role=="subject")))incomplete="consumer_stop_before_processing";
                if(request.ScenarioId=="C09"&&final&&invalid.Count==0)incomplete??=C09Judgement.IncompleteReason(request,members);
            }
        }
        VerifierResultStatus status=invalid.Count>0?VerifierResultStatus.Invalid:incomplete is not null?VerifierResultStatus.Incomplete:VerifierResultStatus.CompleteValid;
        string[] reasons=invalid.Count>0?invalid.ToArray():incomplete is null?[]:[incomplete];
        var block=new Dictionary<string,object?>
        {
            ["schema_version"]=1,["status"]=Status(status),["reasons"]=reasons,["group_id"]=request.GroupId,["kill_count"]=request.Plan.KillCount,
            ["members"]=members.OrderBy(m=>m.Registration!.Role,StringComparer.Ordinal).ThenBy(m=>ReferenceEquals(m,successor)?1:0).Select(m=>new {m.Registration!.Role,m.Registration.InstanceId,m.Registration.NodeName,Rows=m.Rows.Count,ProcessedRows=m.Rows.Count(r=>r.Kind=="processed"),Ending=m.Completion is not null?"completion_receipt":m.Rows.Count>0&&m.Rows[^1].Kind=="kill_intent"?"kill_intent":stopScenario&&m.StopReceipt is not null?"stop_receipt":"none"}).ToArray(),
            ["offset_read"]=new {read.Outcome,read.RequestedPartitions,StartedUtc=Stamp(read.StartedUtc),EndedUtc=Stamp(read.EndedUtc),read.ErrorCode,read.Offsets},
            ["partitions"]=request.Window.Partitions.OrderBy(p=>p.Partition).Select(p=>new {p.Partition,p.Start,p.End,Observed=read.Outcome=="success"?(long?)read.Offsets.FirstOrDefault(o=>o.Partition==p.Partition)?.Offset:null}).ToArray(),
            ["diagnostics"]=diagnostics.Take(64).Select(d=>d with { Detail=Bound(d.Detail,d.Field) }).ToArray()
        };
        if(status==VerifierResultStatus.CompleteValid&&final)
        {
            long once=0,again=0,extra=0,never=0,zombieMessages=0;
            Func<int,long,bool> zombieClass=C14Judgement.ZombieClass(members,read);
            var deliveredIdentities=request.LedgerRows.Where(l=>l.Delivered).Select(l=>((string?)l.Identity.InstanceId,(string?)l.Attempt.AttemptId)).ToHashSet();
            var processedCounts=new Dictionary<(int?,long?),int>();
            foreach(ConsumerRow row in members.SelectMany(m=>m.Rows).Where(r=>r.Kind=="processed"))
                processedCounts[(row.Partition,row.Offset)]=checked(processedCounts.GetValueOrDefault((row.Partition,row.Offset))+1);
            foreach(ConsumedRecord consumed in request.ConsumedRecords.DistinctBy(c=>(c.Partition,c.Offset)))
            {
                if(!request.Window.Partitions.Any(p=>p.Partition==consumed.Partition&&consumed.Offset>=p.Start&&consumed.Offset<p.End)||!deliveredIdentities.Contains((consumed.InstanceId,consumed.AttemptId)))continue;
                int count=processedCounts.GetValueOrDefault(((int?)consumed.Partition,(long?)consumed.Offset));
                if(count==0){if(zombieClass(consumed.Partition,consumed.Offset))zombieMessages++;else never++;}else if(count==1)once++;else{again++;extra+=count-1;}
            }
            block["counts"]=new {ProcessedOnce=once,ProcessedAgain=again,ProcessedAgainExtraRows=extra,CommittedNeverProcessed=never};
            if(request.Plan.SlowMessageMode is not null)block["membership"]=Membership(request,members);
            if(request.Plan.KillCount is not null&&!rebalance)block["reassignment"]=Reassignment(members,cooperative);
            if(request.ScenarioId=="C14")C14Judgement.Block(block,request,members,zombieMessages,first,successor);
            else if(twoSubjects&&overlapScenario)OverlapBlock(block,request,first!,successor!,members.Single(m=>m.Registration!.Role=="witness"));
            else if(twoSubjects)SuccessorBlock(block,request,first!,successor!,members.Single(m=>m.Registration!.Role=="witness"));
            else if(stopScenario)StopBlock(block,request,members);
            if(request.ScenarioId=="K02")K02Judgement.Block(block,request,members);
            if(request.ScenarioId=="K03")K03Judgement.Block(block,request,members);
            if(request.ScenarioId=="K04")K04Judgement.Block(block,request,members);
            if(request.Plan.KillCount is not null&&request.ScenarioId=="C10")block["subject_commit_coverage"]=SubjectCommitCoverage(request,members);
            if(rebalance)RebalanceBlock(block,request,members,instances);
        }
        if(request.ScenarioId=="C09"&&final)C09Judgement.Block(block,request,members,status,incomplete);
        return new(status,JsonSerializer.SerializeToElement(block,JsonOptions),!skip);
        void Add(string reason,ConsumerMember member,ConsumerRow? row=null){invalid.Add(reason);diagnostics.Add(new(reason,member.Registration!.InstanceId,member.Prefix,row?.RowSequence));}
        void CheckSettings(ConsumerMember member)
        {
            ConsumerRegistration r=member.Registration!;IReadOnlyDictionary<string,string> expected=r.Role=="subject"?request.Plan.SubjectSettings:r.Role=="zombie"?request.Plan.ZombieSettings??request.Plan.WitnessSettings:request.Plan.WitnessSettings;
            if(stopScenario&&r.ShutdownMode!=(r.Role=="subject"?request.Plan.ShutdownMode:null))
            {invalid.Add("consumer_configuration_mismatch");diagnostics.Add(new("consumer_configuration_mismatch",r.InstanceId,member.Prefix,Field:"shutdown_mode",Detail:"shutdown mode differs"));}
            var all=new Dictionary<string,string>(expected,StringComparer.Ordinal){["group.id"]=request.GroupId,["client.id"]=r.InstanceId,["bootstrap.servers"]=request.BootstrapServers};
            foreach(string key in all.Keys.Union(r.EffectiveSettings.Keys,StringComparer.Ordinal).Order(StringComparer.Ordinal))
                if(!all.TryGetValue(key,out string? e)||!r.EffectiveSettings.TryGetValue(key,out string? actual)||e!=actual)
                {invalid.Add("consumer_configuration_mismatch");diagnostics.Add(new("consumer_configuration_mismatch",r.InstanceId,member.Prefix,Field:key,Detail:"effective setting differs"));}
        }
    }
    /// <summary>
    /// The partitions a member holds after its partition-event rows up to <paramref name="sequence"/>. Under eager assignment an <c>assigned</c> row is the whole holding and replaces it; under
    /// <c>cooperative-sticky</c> it is incremental and adds to it (ADR-022 Amendment 2, "Holdings"). <c>revoked</c> and <c>lost</c> rows remove their partitions in both.
    /// </summary>
    internal static IReadOnlySet<int> Held(ConsumerMember member,long sequence,bool cooperative)=>Replay(member.Rows.Where(r=>r.Kind=="partition_event"&&r.RowSequence<=sequence),cooperative);
    private static HashSet<int> Replay(IEnumerable<ConsumerRow> events,bool cooperative)
    {
        var held=new HashSet<int>();foreach(ConsumerRow row in events.OrderBy(r=>r.RowSequence))held=Apply(held,row,cooperative);return held;
    }
    private static HashSet<int> Apply(HashSet<int> held,ConsumerRow row,bool cooperative)
    {
        if(row.Event!="assigned"){held.ExceptWith(row.Partitions??[]);return held;}
        if(cooperative){held.UnionWith(row.Partitions??[]);return held;}
        return new HashSet<int>(row.Partitions??[]);
    }
    /// <summary>True when the configuration's effective <c>partition.assignment.strategy</c> is <c>cooperative-sticky</c>, which is the only value C07 sets.</summary>
    internal static bool Cooperative(ConsumerVerificationPlan plan)=>plan.SubjectSettings.TryGetValue("partition.assignment.strategy",out string? strategy)&&strategy=="cooperative-sticky";
    /// <summary>The start snapshot holds <paramref name="expected"/> members: the witness and the first subject instance, and in C14 C0 the zombie too, which takes part in "Start order".</summary>
    private static bool ValidStart(ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members,int expected)
    {
        ConsumerStartSnapshot? snapshot=request.Snapshot;if(snapshot is null||snapshot.GroupId!=request.GroupId||snapshot.Members.Count!=expected||!snapshot.Members.Select(m=>m.InstanceId).Order(StringComparer.Ordinal).SequenceEqual(members.Select(m=>m.Registration!.InstanceId).Order(StringComparer.Ordinal)))return false;
        foreach(ConsumerMember member in members)
        {
            ConsumerSnapshotMember s=snapshot.Members.Single(m=>m.InstanceId==member.Registration!.InstanceId);
            if(s.Role!=member.Registration!.Role||!member.Rows.Any(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.RowSequence<=s.FirstReadLastRowSequence)||member.Rows.Any(r=>r.Kind=="partition_event"&&r.RowSequence>s.FirstReadLastRowSequence&&r.RowSequence<=s.SecondReadLastRowSequence))return false;
        }
        bool cooperative=Cooperative(request.Plan);
        return request.Window.Partitions.All(p=>members.Count(m=>Held(m,snapshot.Members.Single(s=>s.InstanceId==m.Registration!.InstanceId).FirstReadLastRowSequence,cooperative).Contains(p.Partition))==1);
    }
    /// <summary>
    /// The per-repeat membership observation of a scenario whose subject processes one slow message. Only rows before boundary B count,
    /// B being the earlier registration plus the declared window, because neither member closes its consumer before then.
    /// </summary>
    private static object Membership(ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members)
    {
        ConsumerMember subject=members.Single(m=>m.Registration!.Role=="subject"),witness=members.Single(m=>m.Registration!.Role=="witness");
        long subjectFirst=request.Snapshot!.Members.Single(s=>s.InstanceId==subject.Registration!.InstanceId).FirstReadLastRowSequence;
        long witnessFirst=request.Snapshot.Members.Single(s=>s.InstanceId==witness.Registration!.InstanceId).FirstReadLastRowSequence;
        DateTimeOffset boundary=members.Select(m=>m.Registration!.RegisteredUtc).Min()+TimeSpan.FromTicks(request.Plan.WindowMs!.Value*TimeSpan.TicksPerMillisecond);
        ConsumerRow slow=subject.Rows.Single(r=>r.Kind=="processed"&&r.Slow);
        DateTimeOffset started=slow.ProcessingStartedUtc!.Value,ended=slow.Time;
        ConsumerRow[] subjectEvents=subject.Rows.Where(r=>r.Kind=="partition_event"&&r.RowSequence>subjectFirst&&r.Time<boundary).OrderBy(r=>r.RowSequence).ToArray();
        ConsumerRow[] lost=subjectEvents.Where(r=>r.Event=="lost").ToArray();
        ConsumerRow[] witnessAssigned=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&(r.Partitions??[]).Contains(slow.Partition)).ToArray();
        ConsumerRow? takeover=witnessAssigned.Where(r=>r.Time>=started&&r.Time<boundary).MinBy(r=>r.Time);
        long afterLost=0;
        if(lost.Length>0)
        {
            ConsumerRow first=lost[0];IReadOnlyList<int> partitions=first.Partitions??[];
            ConsumerRow? next=subject.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.RowSequence>first.RowSequence).MinBy(r=>r.RowSequence);
            long upper=next?.RowSequence??subject.Rows.Where(r=>r.Time<boundary).Select(r=>r.RowSequence).DefaultIfEmpty(-1).Max()+1;
            afterLost=subject.Rows.Where(r=>r.Kind=="commit"&&r.ErrorCode==0&&r.RowSequence>first.RowSequence&&r.RowSequence<upper)
                .SelectMany(r=>r.Offsets??[]).Count(o=>o.ErrorCode==0&&o.Offset>=0&&partitions.Contains(o.Partition));
        }
        return new
        {
            SlowPartition=slow.Partition,SlowOffset=slow.Offset,
            SlowProcessedRows=members.SelectMany(m=>m.Rows).Count(r=>r.Kind=="processed"&&r.Partition==slow.Partition&&r.Offset==slow.Offset),
            SubjectLostRows=lost.Length,SubjectRevokedRows=subjectEvents.Count(r=>r.Event=="revoked"),
            WitnessAssignedRows=witness.Rows.Count(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.RowSequence>witnessFirst&&r.Time<boundary),
            WitnessAssignedSlowPartitionDuringSlow=witnessAssigned.Any(r=>r.Time>=started&&r.Time<=ended),
            WitnessTakeoverMicroseconds=takeover is null?(long?)null:(takeover.Time-started).Ticks/10,
            SubjectCommitEntriesAfterLost=afterLost
        };
    }
    /// <summary>
    /// ADR-022 Amendment 1, "Invalid run", for a stop item. The subject ends by one stop_observed row, no processed row after it, and no kill intent or completion
    /// receipt; the witness ends by its completion receipt. A second stop_observed row and a processed row after it are this plan's additions to that list.
    /// </summary>
    private static bool StopEndingValid(ConsumerMember member,bool subject)
    {
        if(!subject)return member.Completion is not null&&!member.Rows.Any(r=>r.Kind=="kill_intent");
        if(member.Completion is not null||member.Rows.Any(r=>r.Kind=="kill_intent"))return false;
        ConsumerRow[] stops=member.Rows.Where(r=>r.Kind=="stop_observed").ToArray();
        return stops.Length==1&&!member.Rows.Any(r=>r.Kind=="processed"&&r.RowSequence>stops[0].RowSequence);
    }
    private static bool StopBeforeProcessing(ConsumerMember subject)
    {
        ConsumerRow stop=subject.Rows.Single(r=>r.Kind=="stop_observed");
        return !subject.Rows.Any(r=>r.Kind=="processed"&&r.RowSequence<stop.RowSequence);
    }
    /// <summary>Adds the stop item's evidence keys after counts, in the order the judge's projection expects.</summary>
    private static void StopBlock(Dictionary<string,object?> block,ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members)
    {
        ConsumerMember subject=members.Single(m=>m.Registration!.Role=="subject"),witness=members.Single(m=>m.Registration!.Role=="witness");
        ConsumerRow stop=subject.Rows.Single(r=>r.Kind=="stop_observed");ConsumerStopReceipt receipt=subject.StopReceipt!;
        block["reassignment"]=StopReassignment(subject,witness,stop,Cooperative(request.Plan));
        bool sameUid=request.SubjectPodUid is not null&&string.Equals(request.SubjectPodUid,subject.Registration!.PodUid,StringComparison.Ordinal);
        block["shutdown_margin"]=new{receipt.ShutdownOutcome,ReceiptMicroseconds=FloorMicroseconds(receipt.ReceiptWrittenUtc-stop.Time),
            ProcessEndMicroseconds=sameUid&&request.SubjectProcessEndUtc is DateTimeOffset end?(long?)FloorMicroseconds(end-stop.Time):null};
        block["consumer_errors"]=new{Subject=subject.Rows.Count(r=>r.Kind=="consumer_error"),Witness=witness.Rows.Count(r=>r.Kind=="consumer_error")};
        block["partition_events"]=new{Subject=PartitionEvents(subject),Witness=PartitionEvents(witness)};
        block["subject_commit_entries_after_stop"]=subject.Rows.Where(r=>r.Kind=="commit"&&r.ErrorCode==0&&r.RowSequence>stop.RowSequence)
            .SelectMany(r=>r.Offsets??[]).Count(o=>o.Topic==RunWindow.Topic&&o.Offset>=0&&o.ErrorCode==0);
        if(request.ScenarioId=="C02")
        {
            block["steady_run"]=SteadyRun(request,subject,witness,stop);
            block["witness_rejoin"]=WitnessRejoin(subject,witness,stop,Cooperative(request.Plan));
        }
    }
    /// <summary>
    /// C02 only. Each member's partition events by kind and its <c>consumer_error</c> rows after the start snapshot and strictly before the subject's stop_observed time, so that the stop
    /// itself and what it causes are not counted (ADR-022 Amendment 2). A row counts when its sequence is greater than the member's <c>SecondReadLastRowSequence</c> in the start snapshot.
    /// </summary>
    private static object SteadyRun(ConsumerJudgementRequest request,ConsumerMember subject,ConsumerMember witness,ConsumerRow stop)
    {
        object Member(ConsumerMember member)
        {
            long snapshot=request.Snapshot!.Members.Single(s=>s.InstanceId==member.Registration!.InstanceId).SecondReadLastRowSequence;
            ConsumerRow[] before=member.Rows.Where(r=>r.RowSequence>snapshot&&r.Time<stop.Time).ToArray();
            return new{Assigned=before.Count(r=>r.Kind=="partition_event"&&r.Event=="assigned"),Revoked=before.Count(r=>r.Kind=="partition_event"&&r.Event=="revoked"),
                Lost=before.Count(r=>r.Kind=="partition_event"&&r.Event=="lost"),ConsumerErrors=before.Count(r=>r.Kind=="consumer_error")};
        }
        return new{Subject=Member(subject),Witness=Member(witness)};
    }
    /// <summary>
    /// C02 only. What the witness saw between the subject's stop and its takeover: when it first revoked or lost its assignment (D, which may not exist), and the error codes its commit
    /// callbacks returned before D and after it, up to the takeover row A. The two windows keep a commit result that reaches the record after D (the plan, 3D.3, "Why two kinds and two windows").
    /// </summary>
    private static object WitnessRejoin(ConsumerMember subject,ConsumerMember witness,ConsumerRow stop,bool cooperative)
    {
        static object Unavailable(string reason)=>new{DetectionMicroseconds=(long?)null,DetectionEvent=(string?)null,CommitRowsToDetection=(long?)null,CommitErrorCodesToDetection=(long[]?)null,
            CommitRowsAfterDetection=(long?)null,CommitErrorCodesAfterDetection=(long[]?)null,UnavailableReason=(string?)reason};
        if(subject.Registration!.NodeName!=witness.Registration!.NodeName)return Unavailable("different_nodes");
        ConsumerRow? takeover=WitnessTakeoverRow(subject,witness,stop,cooperative);
        if(takeover is null)return Unavailable("no_reassignment");
        ConsumerRow? detection=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Event is "revoked" or "lost"&&r.Time>=stop.Time&&r.Time<=takeover.Time)
            .OrderBy(r=>r.Time).ThenBy(r=>r.RowSequence).FirstOrDefault();
        DateTimeOffset firstEnd=detection?.Time??takeover.Time;
        ConsumerRow[] first=witness.Rows.Where(r=>r.Kind=="commit"&&r.Time>=stop.Time&&r.Time<=firstEnd).ToArray();
        ConsumerRow[] second=detection is null?[]:witness.Rows.Where(r=>r.Kind=="commit"&&r.Time>firstEnd&&r.Time<=takeover.Time).ToArray();
        static long[] Codes(ConsumerRow[] rows)=>rows.Select(r=>(long)r.ErrorCode).Concat(rows.SelectMany(r=>r.Offsets??[]).Select(o=>(long)o.ErrorCode)).Where(code=>code!=0).Distinct().Order().ToArray();
        return new{DetectionMicroseconds=detection is null?(long?)null:FloorMicroseconds(detection.Time-stop.Time),DetectionEvent=detection?.Event,CommitRowsToDetection=(long?)first.Length,
            CommitErrorCodesToDetection=(long[]?)Codes(first),CommitRowsAfterDetection=(long?)second.Length,CommitErrorCodesAfterDetection=(long[]?)Codes(second),UnavailableReason=(string?)null};
    }
    /// <summary>The subject instance named in the start snapshot, which is the first instance of two; null unless the snapshot names exactly one of the subjects.</summary>
    private static ConsumerMember? FirstInstance(ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members)
    {
        ConsumerStartSnapshot? snapshot=request.Snapshot;if(snapshot is null)return null;
        ConsumerMember[] named=members.Where(m=>m.Registration!.Role=="subject"&&snapshot.Members.Any(s=>s.InstanceId==m.Registration.InstanceId)).ToArray();
        return named.Length==1?named[0]:null;
    }
    /// <summary>The successor of C06 runs to its window end: a completion receipt, and neither a kill intent nor a stop row.</summary>
    private static bool SuccessorEndingValid(ConsumerMember member)=>member.Completion is not null&&!member.Rows.Any(r=>r.Kind is "kill_intent" or "stop_observed");
    /// <summary>
    /// Adds the evidence keys of a stop item with two subject instances after counts. They are the stop item's keys, with <c>consumer_errors</c> and <c>partition_events</c>
    /// per member (the subject is the first instance), and <c>witness_rebalance</c> and <c>successor_same_partitions</c> at the end.
    /// </summary>
    private static void SuccessorBlock(Dictionary<string,object?> block,ConsumerJudgementRequest request,ConsumerMember first,ConsumerMember successor,ConsumerMember witness)
    {
        ConsumerRow stop=first.Rows.Single(r=>r.Kind=="stop_observed");ConsumerStopReceipt receipt=first.StopReceipt!;
        block["reassignment"]=SuccessorReassignment(first,successor,witness,stop,Cooperative(request.Plan));
        bool sameUid=request.SubjectPodUid is not null&&string.Equals(request.SubjectPodUid,first.Registration!.PodUid,StringComparison.Ordinal);
        block["shutdown_margin"]=new{receipt.ShutdownOutcome,ReceiptMicroseconds=FloorMicroseconds(receipt.ReceiptWrittenUtc-stop.Time),
            ProcessEndMicroseconds=sameUid&&request.SubjectProcessEndUtc is DateTimeOffset end?(long?)FloorMicroseconds(end-stop.Time):null};
        block["consumer_errors"]=new{Subject=first.Rows.Count(r=>r.Kind=="consumer_error"),Successor=successor.Rows.Count(r=>r.Kind=="consumer_error"),Witness=witness.Rows.Count(r=>r.Kind=="consumer_error")};
        block["partition_events"]=new{Subject=PartitionEvents(first),Successor=PartitionEvents(successor),Witness=PartitionEvents(witness)};
        block["subject_commit_entries_after_stop"]=first.Rows.Where(r=>r.Kind=="commit"&&r.ErrorCode==0&&r.RowSequence>stop.RowSequence)
            .SelectMany(r=>r.Offsets??[]).Count(o=>o.Topic==RunWindow.Topic&&o.Offset>=0&&o.ErrorCode==0);
        block["witness_rebalance"]=WitnessRebalance(request,witness,stop);
        IReadOnlySet<int> held=Held(first,stop.RowSequence,Cooperative(request.Plan));
        ConsumerRow? firstAssigned=successor.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned").MinBy(r=>r.RowSequence);
        block["successor_same_partitions"]=firstAssigned is null?(bool?)null:held.SetEquals(firstAssigned.Partitions??[]);
    }
    /// <summary>
    /// C07 only. The stop keys of C06 without its two successor keys, then the four overlap keys. The first instance is "subject", the second subject instance is "successor" in the block's
    /// members (it is the overlap instance, not a replacement), and every time is read from the rows of the three members on one node (ADR-022 Amendment 2, "Holdings" and "Overlap"; plan c07-run 3D.3).
    /// </summary>
    private static void OverlapBlock(Dictionary<string,object?> block,ConsumerJudgementRequest request,ConsumerMember first,ConsumerMember overlap,ConsumerMember witness)
    {
        bool cooperative=Cooperative(request.Plan);
        ConsumerRow stop=first.Rows.Single(r=>r.Kind=="stop_observed");ConsumerStopReceipt receipt=first.StopReceipt!;
        (long? takeoverMicroseconds,string? unavailableReason,DateTimeOffset? takeover)=OverlapTakeover(first,overlap,witness,stop,cooperative);
        block["reassignment"]=new {Microseconds=takeoverMicroseconds,UnavailableReason=unavailableReason};
        bool sameUid=request.SubjectPodUid is not null&&string.Equals(request.SubjectPodUid,first.Registration!.PodUid,StringComparison.Ordinal);
        block["shutdown_margin"]=new{receipt.ShutdownOutcome,ReceiptMicroseconds=FloorMicroseconds(receipt.ReceiptWrittenUtc-stop.Time),
            ProcessEndMicroseconds=sameUid&&request.SubjectProcessEndUtc is DateTimeOffset end?(long?)FloorMicroseconds(end-stop.Time):null};
        block["consumer_errors"]=new{Subject=first.Rows.Count(r=>r.Kind=="consumer_error"),Successor=overlap.Rows.Count(r=>r.Kind=="consumer_error"),Witness=witness.Rows.Count(r=>r.Kind=="consumer_error")};
        block["partition_events"]=new{Subject=PartitionEvents(first),Successor=PartitionEvents(overlap),Witness=PartitionEvents(witness)};
        block["subject_commit_entries_after_stop"]=first.Rows.Where(r=>r.Kind=="commit"&&r.ErrorCode==0&&r.RowSequence>stop.RowSequence)
            .SelectMany(r=>r.Offsets??[]).Count(o=>o.Topic==RunWindow.Topic&&o.Offset>=0&&o.ErrorCode==0);
        // The overlap instance's registration is written on its node before it constructs its consumer (ADR-022 "Registration"), so it is the start of the join window.
        DateTimeOffset joinStart=overlap.Registration!.RegisteredUtc;
        block["overlap_assigned_before_stop"]=OverlapAssignedBeforeStop(overlap,stop,cooperative);
        block["witness_held_at_start"]=(long)Held(witness,request.Snapshot!.Members.Single(s=>s.InstanceId==witness.Registration!.InstanceId).FirstReadLastRowSequence,cooperative).Count;
        block["witness_revoked"]=new{Join=WitnessRevokedIn(witness,joinStart,stop.Time,false),Leave=takeover is null?null:WitnessRevokedIn(witness,stop.Time,takeover.Value,true)};
        block["witness_gap"]=new{JoinMicroseconds=(long?)LongestIdleMicroseconds(witness,joinStart,stop.Time),LeaveMicroseconds=LeaveGap(witness,stop.Time,takeover)};
    }
    /// <summary>
    /// Timed from the first instance's stop_observed row to the earliest assigned row, of the witness or the overlap instance, at or after it at which the two members together hold every partition
    /// the first instance held at that row. The three members must share a node, or the time is not available.
    /// </summary>
    private static (long? Microseconds,string? UnavailableReason,DateTimeOffset? Takeover) OverlapTakeover(ConsumerMember first,ConsumerMember overlap,ConsumerMember witness,ConsumerRow stop,bool cooperative)
    {
        string node=first.Registration!.NodeName;
        if(overlap.Registration!.NodeName!=node||witness.Registration!.NodeName!=node)return (null,"different_nodes",null);
        IReadOnlySet<int> held=Held(first,stop.RowSequence,cooperative);
        foreach(ConsumerRow row in witness.Rows.Concat(overlap.Rows).Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.Time>=stop.Time).OrderBy(r=>r.Time))
        {
            HashSet<int> together=new(HeldAt(witness,row.Time,cooperative));together.UnionWith(HeldAt(overlap,row.Time,cooperative));
            if(held.All(together.Contains))return (FloorMicroseconds(row.Time-stop.Time),null,row.Time);
        }
        return (null,"no_reassignment",null);
    }
    /// <summary>The member's holding after every partition-event row with <c>event_utc</c> at or before <paramref name="time"/>, replayed in row-sequence order.</summary>
    internal static HashSet<int> HeldAt(ConsumerMember member,DateTimeOffset time,bool cooperative)=>Replay(member.Rows.Where(r=>r.Kind=="partition_event"&&r.Time<=time),cooperative);
    /// <summary>True when, after some partition-event row earlier than the stop, the overlap instance's replayed holding is not empty: it held a partition before the first instance left.</summary>
    private static bool OverlapAssignedBeforeStop(ConsumerMember overlap,ConsumerRow stop,bool cooperative)
    {
        var held=new HashSet<int>();
        foreach(ConsumerRow row in overlap.Rows.Where(r=>r.Kind=="partition_event").OrderBy(r=>r.RowSequence))
        {
            held=Apply(held,row,cooperative);
            if(row.Time<stop.Time&&held.Count>0)return true;
        }
        return false;
    }
    /// <summary>
    /// The witness's <c>revoked</c> and <c>lost</c> rows, in rows and in partitions, with <c>event_utc</c> at or after <paramref name="from"/> and before <paramref name="to"/>, or at or before it when
    /// <paramref name="inclusiveEnd"/> is set. The join window ends before the first instance's stop and the leave window ends at the takeover, which the stop row cannot share with a join row.
    /// </summary>
    internal static object WitnessRevokedIn(ConsumerMember witness,DateTimeOffset from,DateTimeOffset to,bool inclusiveEnd)
    {
        ConsumerRow[] inside=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Time>=from&&(inclusiveEnd?r.Time<=to:r.Time<to)).ToArray();
        ConsumerRow[] revoked=inside.Where(r=>r.Event=="revoked").ToArray(),lost=inside.Where(r=>r.Event=="lost").ToArray();
        return new{RevokedRows=(long)revoked.Length,RevokedPartitions=revoked.Sum(r=>(long)(r.Partitions?.Count??0)),LostRows=(long)lost.Length,LostPartitions=lost.Sum(r=>(long)(r.Partitions?.Count??0))};
    }
    /// <summary>The leave window's longest idle time: from the stop to the start of the witness's first message that starts after the takeover; null without a takeover or such a message.</summary>
    private static long? LeaveGap(ConsumerMember witness,DateTimeOffset stop,DateTimeOffset? takeover)
    {
        if(takeover is null)return null;
        DateTimeOffset? next=witness.Rows.Where(r=>r.Kind=="processed"&&(r.ProcessingStartedUtc??r.Time)>takeover.Value).Select(r=>(DateTimeOffset?)(r.ProcessingStartedUtc??r.Time)).Min();
        return next is null?null:LongestIdleMicroseconds(witness,stop,next.Value);
    }
    /// <summary>
    /// The longest time in [<paramref name="from"/>, <paramref name="to"/>] in which no processed row of the witness was being processed, floored to microseconds. A processed row occupies
    /// [<c>processing_started_utc</c>, <c>processing_ended_utc</c>]; rows that overlap leave no idle time between them; an interval with no processed row is idle throughout, and one that ends before it starts is empty.
    /// </summary>
    private static long LongestIdleMicroseconds(ConsumerMember witness,DateTimeOffset from,DateTimeOffset to)
    {
        if(to<=from)return 0;
        DateTimeOffset cursor=from;TimeSpan longest=TimeSpan.Zero;
        foreach(ConsumerRow row in witness.Rows.Where(r=>r.Kind=="processed").OrderBy(r=>r.ProcessingStartedUtc??r.Time))
        {
            DateTimeOffset start=row.ProcessingStartedUtc??row.Time;
            if(start>=to)break;
            if(start>cursor&&start-cursor>longest)longest=start-cursor;
            if(row.Time>cursor)cursor=row.Time;
            if(cursor>=to)return FloorMicroseconds(longest);
        }
        if(to-cursor>longest)longest=to-cursor;
        return FloorMicroseconds(longest);
    }
    /// <summary>
    /// Timed from the first instance's stop_observed row to the earliest assigned row, of the witness or the successor, at or after it that holds every partition
    /// the first instance held then. A witness row wins a tie in time. The taker must be on the first instance's node, or the time is not available.
    /// </summary>
    private static object SuccessorReassignment(ConsumerMember first,ConsumerMember successor,ConsumerMember witness,ConsumerRow stop,bool cooperative)
    {
        IReadOnlySet<int> held=Held(first,stop.RowSequence,cooperative);
        (ConsumerRow Row,ConsumerMember Member,int Order)? taker=null;
        foreach((ConsumerMember member,int order) in new[]{(witness,0),(successor,1)})
            foreach(ConsumerRow row in member.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.Time>=stop.Time&&held.All(p=>(r.Partitions??[]).Contains(p))))
                if(taker is null||row.Time<taker.Value.Row.Time||row.Time==taker.Value.Row.Time&&order<taker.Value.Order)taker=(row,member,order);
        if(taker is null)return new {Microseconds=(long?)null,UnavailableReason=(string?)"no_reassignment",Member=(string?)null};
        if(taker.Value.Member.Registration!.NodeName!=first.Registration!.NodeName)return new {Microseconds=(long?)null,UnavailableReason=(string?)"different_nodes",Member=(string?)null};
        return new {Microseconds=(long?)FloorMicroseconds(taker.Value.Row.Time-stop.Time),UnavailableReason=(string?)null,Member=(string?)(taker.Value.Order==0?"witness":"successor")};
    }
    /// <summary>
    /// The witness's partition events by kind in the interval that starts at the first instance's stop_observed row and ends at the earlier of that time plus the subject's
    /// session timeout less the 3000 ms heartbeat interval, and the witness's registration plus the member window, so that its own final close is never counted.
    /// The interval is half-open: a row at its end is not counted.
    /// </summary>
    private static object WitnessRebalance(ConsumerJudgementRequest request,ConsumerMember witness,ConsumerRow stop)
    {
        long sessionMs=long.Parse(request.Plan.SubjectSettings["session.timeout.ms"],System.Globalization.CultureInfo.InvariantCulture);
        DateTimeOffset start=stop.Time,sessionEnd=start+TimeSpan.FromTicks((sessionMs-3000)*TimeSpan.TicksPerMillisecond);
        DateTimeOffset windowEnd=witness.Registration!.RegisteredUtc+TimeSpan.FromTicks(request.Plan.MemberWindowMs!.Value*TimeSpan.TicksPerMillisecond);
        DateTimeOffset end=sessionEnd<windowEnd?sessionEnd:windowEnd;
        ConsumerRow[] inside=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Time>=start&&r.Time<end).ToArray();
        return new{Assigned=inside.Count(r=>r.Event=="assigned"),Revoked=inside.Count(r=>r.Event=="revoked"),Lost=inside.Count(r=>r.Event=="lost"),
            ObservedMicroseconds=end<start?0L:FloorMicroseconds(end-start)};
    }
    /// <summary>
    /// Adds the C04 evidence keys after counts: each member's <c>consumer_error</c> rows, each member's partition events by kind, and, in C0, what the witness saw around each restart.
    /// A member's events count after its first <c>assigned</c> row, which is its start assignment, and before boundary B, the earliest registration of any member plus the window,
    /// the same boundary for every member because no member closes its consumer before it.
    /// </summary>
    private static void RebalanceBlock(Dictionary<string,object?> block,ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members,ConsumerMember[] instances)
    {
        ConsumerMember witness=members.Single(m=>m.Registration!.Role=="witness");
        DateTimeOffset boundary=members.Select(m=>m.Registration!.RegisteredUtc).Min()+TimeSpan.FromTicks(request.Plan.RebalanceWindowMs!.Value*TimeSpan.TicksPerMillisecond);
        var named=new List<(string Name,ConsumerMember Member)>{("witness",witness)};
        for(int index=0;index<instances.Length;index++)named.Add(($"subject_{index+1}",instances[index]));
        var errors=new Dictionary<string,object?>(StringComparer.Ordinal);var events=new Dictionary<string,object?>(StringComparer.Ordinal);
        foreach((string name,ConsumerMember member) in named)
        {
            errors[name]=(long)member.Rows.Count(r=>r.Kind=="consumer_error");
            ConsumerRow? start=member.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned").MinBy(r=>r.RowSequence);
            ConsumerRow[] counted=start is null?[]:member.Rows.Where(r=>r.Kind=="partition_event"&&r.RowSequence>start.RowSequence&&r.Time<boundary).ToArray();
            events[name]=new{Assigned=counted.Count(r=>r.Event=="assigned"),Revoked=counted.Count(r=>r.Event=="revoked"),Lost=counted.Count(r=>r.Event=="lost")};
        }
        block["member_consumer_errors"]=errors;
        block["rebalance_events"]=events;
        if(request.Plan.KillCount is null)return;
        var restarts=new List<object>();
        for(int index=1;index<instances.Length;index++)
        {
            ConsumerMember instance=instances[index];DateTimeOffset registered=instance.Registration!.RegisteredUtc;
            ConsumerRow? assigned=instance.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&(r.Partitions??[]).Count>0).MinBy(r=>r.RowSequence);
            DateTimeOffset end=assigned?.Time??(instance.Rows.Count>0?instance.Rows[^1].Time:registered);
            ConsumerRow[] inside=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Time>=registered&&r.Time<=end).ToArray();
            restarts.Add(new{Instance=index+1,RegisteredToAssignedMicroseconds=assigned is null?(long?)null:FloorMicroseconds(assigned.Time-registered),
                WitnessAssigned=inside.Count(r=>r.Event=="assigned"),WitnessRevoked=inside.Count(r=>r.Event=="revoked"),WitnessLost=inside.Count(r=>r.Event=="lost")});
        }
        block["restart_rebalance"]=restarts;
    }
    private static long FloorMicroseconds(TimeSpan span){long ticks=span.Ticks,whole=ticks/10;return ticks%10<0?whole-1:whole;}
    /// <summary>The member's partition events of each kind after its first assigned row, which is the start assignment and is not counted.</summary>
    internal static object PartitionEvents(ConsumerMember member)
    {
        ConsumerRow? first=member.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned").MinBy(r=>r.RowSequence);
        ConsumerRow[] later=first is null?[]:member.Rows.Where(r=>r.Kind=="partition_event"&&r.RowSequence>first.RowSequence).ToArray();
        return new{Assigned=later.Count(r=>r.Event=="assigned"),Revoked=later.Count(r=>r.Event=="revoked"),Lost=later.Count(r=>r.Event=="lost")};
    }
    /// <summary>Timed from the subject's stop_observed row to the earliest witness assignment at or after it that holds every partition the subject held then.</summary>
    private static object StopReassignment(ConsumerMember subject,ConsumerMember witness,ConsumerRow stop,bool cooperative)
    {
        if(subject.Registration!.NodeName!=witness.Registration!.NodeName)return new {Microseconds=(long?)null,UnavailableReason=(string?)"different_nodes"};
        ConsumerRow? assigned=WitnessTakeoverRow(subject,witness,stop,cooperative);
        return new {Microseconds=assigned is null?(long?)null:FloorMicroseconds(assigned.Time-stop.Time),UnavailableReason=assigned is null?"no_reassignment":(string?)null};
    }
    /// <summary>The earliest witness assigned row at or after the subject's stop_observed row that holds every partition the subject held then, or null.</summary>
    private static ConsumerRow? WitnessTakeoverRow(ConsumerMember subject,ConsumerMember witness,ConsumerRow stop,bool cooperative)
    {
        IReadOnlySet<int> held=Held(subject,stop.RowSequence,cooperative);
        return witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.Time>=stop.Time&&held.All(p=>(r.Partitions??[]).Contains(p))).MinBy(r=>r.Time);
    }
    private static object Reassignment(IReadOnlyList<ConsumerMember> members,bool cooperative)
    {
        ConsumerMember subject=members.Single(m=>m.Registration!.Role=="subject"),witness=members.Single(m=>m.Registration!.Role=="witness");
        if(subject.Registration!.NodeName!=witness.Registration!.NodeName)return new {Microseconds=(long?)null,UnavailableReason=(string?)"different_nodes"};
        ConsumerRow last=subject.Rows[^1];IReadOnlySet<int> held=Held(subject,last.RowSequence,cooperative);
        ConsumerRow? assigned=witness.Rows.Where(r=>r.Kind=="partition_event"&&r.Event=="assigned"&&r.Time>=last.Time&&held.All(p=>(r.Partitions??[]).Contains(p))).MinBy(r=>r.Time);
        return new {Microseconds=assigned is null?(long?)null:(assigned.Time-last.Time).Ticks/10,UnavailableReason=assigned is null?"no_reassignment":(string?)null};
    }
    /// <summary>
    /// The partitions the subject held at the start line that have messages in the run window, and which of them the subject never committed
    /// before its kill-intent row. A commit counts when its row and its entry for the run topic and the partition both have error code 0 and the offset is at least 0.
    /// </summary>
    private static object SubjectCommitCoverage(ConsumerJudgementRequest request,IReadOnlyList<ConsumerMember> members)
    {
        ConsumerMember subject=members.Single(m=>m.Registration!.Role=="subject");
        long start=request.Snapshot!.Members.Single(s=>s.InstanceId==subject.Registration!.InstanceId).FirstReadLastRowSequence;
        IReadOnlySet<int> held=Held(subject,start,Cooperative(request.Plan));
        long kill=subject.Rows.Single(r=>r.Kind=="kill_intent").RowSequence;
        int[] qualifying=request.Window.Partitions.Where(p=>p.Start<p.End&&held.Contains(p.Partition)).Select(p=>p.Partition).Distinct().Order().ToArray();
        int[] uncovered=qualifying.Where(partition=>!subject.Rows.Any(r=>r.Kind=="commit"&&r.ErrorCode==0&&r.RowSequence<kill&&
            (r.Offsets??[]).Any(o=>o.Topic==RunWindow.Topic&&o.Partition==partition&&o.Offset>=0&&o.ErrorCode==0))).ToArray();
        return new {QualifyingPartitions=qualifying,UncoveredPartitions=uncovered};
    }
    private static string Status(VerifierResultStatus status)=>status switch{VerifierResultStatus.CompleteValid=>"complete_valid",VerifierResultStatus.Invalid=>"invalid",_=>"incomplete"};
    internal static string? Stamp(DateTimeOffset? time)=>time?.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'",System.Globalization.CultureInfo.InvariantCulture);
    private static string? Bound(string? text,string? field)
    {
        if(field is not null&&(field.Contains("sasl",StringComparison.OrdinalIgnoreCase)||field.Contains("token",StringComparison.OrdinalIgnoreCase)))return "redacted";
        if(text is null)return null;while(Encoding.UTF8.GetByteCount(text)>256)text=text[..^1];return text;
    }
}
