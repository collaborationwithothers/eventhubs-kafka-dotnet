{{- /*
The producer subject pod of K03-producer and K03-heap-limit (docs/operations/chart-contract.md "Producer subject Job"): the producer whose
memory is studied, and beside it the publisher that keeps its journal when the producer is killed (docs/adr/ADR-024.md).
values.schema.json accepts the mode only for those two scenarios with runtime.producer_subject present.
*/ -}}
{{- define "parchwell.producerSubjectJob" -}}
{{- $r := .Values.runtime -}}
{{- $bounds := $r.bounds.producer_subject -}}
{{- $job := include "parchwell.jobName" . -}}
{{- $memory := printf "%dMi" (int $r.producer_subject.memory_limit_mib) -}}
{{- $heapLimit := eq .Values.scenario_id "K03-heap-limit" -}}
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ $job | quote }}
  namespace: parchwell
  labels:
    {{- include "parchwell.labels" . | nindent 4 }}
    parchwell.io/role: "loadgen"
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 0
  podReplacementPolicy: Failed
  activeDeadlineSeconds: 900
  template:
    metadata:
      labels:
        {{- include "parchwell.labels" . | nindent 8 }}
        parchwell.io/role: "loadgen"
        azure.workload.identity/use: "true"
    spec:
      serviceAccountName: {{ $r.service_accounts.loadgen.name | quote }}
      automountServiceAccountToken: false
      restartPolicy: Never
      terminationGracePeriodSeconds: {{ $r.bounds.execution.termination_grace_seconds }}
      # The publisher finds the producer in /proc, so the two containers share one process namespace.
      shareProcessNamespace: true
      nodeSelector:
        workload: "loadgen"
      tolerations:
        - key: workload
          operator: Equal
          value: loadgen
          effect: NoSchedule
      securityContext:
        runAsUser: 1654
        runAsGroup: 1654
        fsGroup: 1654
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        {{- /* The publisher is listed first so that it is started first. */}}
        {{- range $role := list "publisher" "producer" }}
        {{- $isProducer := eq $role "producer" }}
        - name: {{ $role }}
          image: {{ $r.loadgen_image | quote }}
          imagePullPolicy: IfNotPresent
          {{- if $isProducer }}
          # The publisher recognises the producer by this exact first argument.
          command: ["/app/Parchwell.LoadGen"]
          args: ["--k03-producer"]
          {{- else }}
          command: ["dotnet", "/app/Parchwell.LoadGen.dll"]
          args: ["--k03-publisher"]
          {{- end }}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          resources:
            {{- if $isProducer }}
            requests:
              cpu: "1"
              memory: {{ $memory }}
            limits:
              cpu: "2"
              memory: {{ $memory }}
            {{- else }}
            requests:
              cpu: 500m
              memory: 1Gi
            limits:
              cpu: "1"
              memory: 1Gi
            {{- end }}
          env:
            {{- if $heapLimit }}
            - name: ProducerSubject__QueueLimitKbytes
              value: {{ include "parchwell.envValue" $r.producer_subject.queue_limit_kbytes | quote }}
            - name: ProducerSubject__PayloadMode
              value: "new_per_message"
            {{- if and $isProducer (hasKey $r.producer_subject "heap_limit_percent") }}
            # The runtime reads this variable as hexadecimal.
            - name: DOTNET_GCHeapHardLimitPercent
              value: {{ printf "0x%02X" (int $r.producer_subject.heap_limit_percent) | quote }}
            {{- end }}
            {{- end }}
            {{- range $name, $value := dict "Role" $role "RunId" $r.run_id "Phase" $r.phase "ConfigurationId" $.Values.configuration_id "RepeatNumber" (printf "%d" (int $r.repeat)) "JobName" $job "SourceCommit" $r.source_commit "NamespaceName" $r.eventhubs.namespace_name "ScenarioId" $.Values.scenario_id "Topic" "k03-producer" "BlobEndpoint" $r.blob.account_url "BlobContainer" "ledger" "StallMode" $r.producer_subject.stall_mode "MemoryLimitMib" (printf "%d" (int $r.producer_subject.memory_limit_mib)) "ProcessLifetimeSeconds" (include "parchwell.envValue" (ternary $bounds.ProducerProcessLifetimeSeconds $bounds.PublisherProcessLifetimeSeconds $isProducer)) }}
            - name: {{ printf "ProducerSubject__%s" $name }}
              value: {{ $value | quote }}
            {{- end }}
            {{- range $name := list "PayloadBytes" "RatePerSecond" "WindowSeconds" "WarmupCapSeconds" "WindowDelaySeconds" "MemoryIntervalMs" "PartitionCount" "MaxJournalBytes" "MaxRecordBytes" }}
            - name: {{ printf "ProducerSubject__%s" $name }}
              value: {{ include "parchwell.envValue" (index $bounds $name) | quote }}
            {{- end }}
            - name: ProducerSubject__PodName
              valueFrom: {fieldRef: {fieldPath: metadata.name}}
            - name: ProducerSubject__PodUid
              valueFrom: {fieldRef: {fieldPath: metadata.uid}}
          volumeMounts:
            - name: work
              mountPath: /work
            - name: tmp
              mountPath: /tmp
        {{- end }}
      volumes:
        - name: work
          emptyDir:
            sizeLimit: 1Gi
        - name: tmp
          emptyDir: {}
{{- end -}}

{{- /*
The phase judge of K03-producer and K03-heap-limit (docs/operations/verifier-contract.md "Producer-subject judgement"): the verifier in its own mode, with the
identity, node pool, security contexts, resources and volumes of the idle-observation judge. It builds no Kafka client and registers no
native monitoring. values.schema.json accepts it only for those two scenarios in mode judge with runtime.producer_subject_repeats.
*/ -}}
{{- define "parchwell.producerSubjectJudgeJob" -}}
{{- $r := .Values.runtime -}}
{{- $bounds := $r.bounds.producer_subject_judge -}}
{{- if ne $r.phase .Values.configuration_id }}{{ fail "producer-subject judge phase and configuration must be equal" }}{{ end -}}
{{- $job := include "parchwell.jobName" . -}}
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ $job | quote }}
  namespace: parchwell
  labels:
    {{- include "parchwell.labels" . | nindent 4 }}
    parchwell.io/role: "verifier"
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 0
  activeDeadlineSeconds: {{ int $bounds.execution.judge_job_seconds }}
  template:
    metadata:
      labels:
        {{- include "parchwell.labels" . | nindent 8 }}
        parchwell.io/role: "verifier"
        azure.workload.identity/use: "true"
    spec:
      serviceAccountName: {{ $r.service_accounts.verifier.name | quote }}
      automountServiceAccountToken: false
      restartPolicy: Never
      terminationGracePeriodSeconds: {{ $bounds.execution.termination_grace_seconds }}
      nodeSelector:
        workload: "workload"
      securityContext:
        runAsUser: 1654
        runAsGroup: 1654
        fsGroup: 1654
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: verifier
          image: {{ $r.verifier_image | quote }}
          imagePullPolicy: IfNotPresent
          args: ["--producer-subject-judge"]
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          resources:
            requests:
              cpu: "1"
              memory: 2Gi
            limits:
              cpu: "3"
              memory: 12Gi
          env:
            - name: Telemetry__ConnectionString
              value: {{ $r.application_insights_connection_string | quote }}
            - name: Telemetry__ServiceName
              value: "Parchwell.Verifier"
            - name: Telemetry__ServiceInstanceId
              valueFrom: {fieldRef: {fieldPath: metadata.name}}
            - name: Telemetry__ScenarioId
              value: {{ $.Values.scenario_id | quote }}
            - name: Telemetry__RunId
              value: {{ $r.run_id | quote }}
            {{- $fields := dict "RunId" $r.run_id "Phase" $r.phase "ConfigurationId" $.Values.configuration_id "SourceCommit" $r.source_commit "JobName" $job "NamespaceName" $r.eventhubs.namespace_name "ServiceAccount" $r.service_accounts.verifier.name "WorkloadIdentityClientId" $r.service_accounts.verifier.client_id "ScenarioId" $.Values.scenario_id "ScenarioRoot" "/app" "BlobServiceUri" $r.blob.account_url "LedgerContainer" $r.blob.containers.ledger "VerifierContainer" "verifier" "LoadGenImage" $r.loadgen_image "VerifierImage" $r.verifier_image "RepeatEvidence" $r.producer_subject_repeats -}}
            {{- range $key, $value := $bounds.judge -}}{{- $_ := set $fields (printf "Limits__%s" $key) $value -}}{{- end -}}
            {{- range $key, $value := $r.bounds.scenario_parsing -}}{{- $_ := set $fields (printf "ScenarioLoadOptions__%s" $key) $value -}}{{- end }}
            {{- range $key, $value := $fields }}
            - name: {{ printf "ProducerSubjectJudge__%s" $key }}
              value: {{ include "parchwell.envValue" $value | quote }}
            {{- end }}
            - name: ProducerSubjectJudge__PodName
              valueFrom: {fieldRef: {fieldPath: metadata.name}}
            - name: ProducerSubjectJudge__PodUid
              valueFrom: {fieldRef: {fieldPath: metadata.uid}}
          volumeMounts:
            - name: work
              mountPath: /work
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: work
          emptyDir: {sizeLimit: 8Gi}
        - name: tmp
          emptyDir: {}
{{- end -}}
