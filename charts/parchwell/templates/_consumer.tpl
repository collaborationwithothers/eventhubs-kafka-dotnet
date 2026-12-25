{{- /* Scenarios that run consumer member Jobs and the consumer verifier modes. */ -}}
{{- define "parchwell.consumerScenarios" -}}C01 C02 C03 C04 C06 C07 C10 C14 C18 K02 K03 K04{{- end -}}
{{- define "parchwell.isConsumerScenario" -}}
{{- if has .Values.scenario_id (splitList " " (include "parchwell.consumerScenarios" .)) -}}true{{- end -}}
{{- end -}}

{{- /* One consumer group member (subject or witness). The worker binds ConsumerProcessing__* with unknown names rejected. */ -}}
{{- define "parchwell.consumerJob" -}}
{{- $r := .Values.runtime -}}
{{- /* The overlap instance of C07, of C14 C1 and, in C06 C1, of the C14 fencing smoke is a second subject: its Job name differs, its role does not. The zombie of C14 C0 has the role zombie and otherwise renders as a witness. */ -}}
{{- $role := ternary "subject" (trimPrefix "consumer-" $r.mode) (eq $r.mode "consumer-overlap") -}}
{{- $job := include "parchwell.jobName" . -}}
{{- $account := index $r.service_accounts "enrichment-consumer" -}}
{{- if not (include "parchwell.isConsumerScenario" .) }}{{ fail "consumer member modes require scenario C01, C02, C03, C04, C06, C07, C10, C14, C18, K02, K03 or K04" }}{{ end -}}
{{- if not (has .Values.configuration_id (list "C0" "C1")) }}{{ fail "consumer member modes require configuration C0 or C1" }}{{ end -}}
{{- if ne $r.phase .Values.configuration_id }}{{ fail "phase must equal configuration for consumer members" }}{{ end -}}
{{- if not $r.enrichment_image }}{{ fail "consumer members require enrichment_image" }}{{ end -}}
{{- if not $account }}{{ fail "consumer members require the enrichment-consumer service account" }}{{ end -}}
{{- if and $r.loadgen_job_name (ne $r.loadgen_job_name (printf "%s-%s-r%d-loadgen" $r.run_id (lower $r.phase) (int $r.repeat))) }}{{ fail "loadgen_job_name must equal the derived producer Job name" }}{{ end -}}
{{- if or (contains " " $r.blob.account_url) (contains "\t" $r.blob.account_url) }}{{ fail "blob account URL must be an HTTPS account-root URI" }}{{ end -}}
{{- if ne $r.eventhubs.bootstrap_servers (printf "%s.servicebus.windows.net:9093" $r.eventhubs.namespace_name) }}{{ fail "bootstrap_servers must match namespace_name" }}{{ end -}}
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ $job | quote }}
  namespace: parchwell
  labels:
    {{- include "parchwell.labels" . | nindent 4 }}
    parchwell.io/role: "enrichment-consumer"
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 0
  podReplacementPolicy: Failed
  activeDeadlineSeconds: {{ int $r.bounds.execution.consumer_job_seconds }}
  template:
    metadata:
      labels:
        {{- include "parchwell.labels" . | nindent 8 }}
        parchwell.io/role: "enrichment-consumer"
        azure.workload.identity/use: "true"
    spec:
      serviceAccountName: {{ $account.name | quote }}
      automountServiceAccountToken: false
      restartPolicy: Never
      {{- /* The subject kills itself with signal 9; a pod's PID 1 ignores that, so no worker may be PID 1. */}}
      shareProcessNamespace: true
      terminationGracePeriodSeconds: {{ $r.bounds.execution.termination_grace_seconds }}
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
        - name: "enrichment-consumer"
          image: {{ $r.enrichment_image | quote }}
          imagePullPolicy: IfNotPresent
          args: ["--consumer-processing"]
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          resources:
            requests:
              cpu: {{ if hasKey $r "consumer_cpu_limit_millicores" }}{{ printf "%dm" (min 500 (int $r.consumer_cpu_limit_millicores)) }}{{ else }}500m{{ end }}
              memory: {{ if hasKey $r "consumer_memory_limit_mib" }}{{ printf "%dMi" (min 1024 (int $r.consumer_memory_limit_mib)) | quote }}{{ else }}1Gi{{ end }}
            limits:
              cpu: {{ if hasKey $r "consumer_cpu_limit_millicores" }}{{ printf "%dm" (int $r.consumer_cpu_limit_millicores) | quote }}{{ else }}"1500m"{{ end }}
              memory: {{ if hasKey $r "consumer_memory_limit_mib" }}{{ printf "%dMi" (int $r.consumer_memory_limit_mib) | quote }}{{ else }}4Gi{{ end }}
          env:
            - name: NativeMonitoring__BlobEndpoint
              value: {{ $r.blob.account_url | quote }}
            - name: NativeMonitoring__BlobContainer
              value: "native-monitoring"
            - name: NativeMonitoring__RunId
              value: {{ $r.run_id | quote }}
            - name: NativeMonitoring__ScenarioId
              value: {{ $.Values.scenario_id | quote }}
            - name: NativeMonitoring__JobName
              value: {{ $job | quote }}
            - name: NativeMonitoring__PodUid
              valueFrom: {fieldRef: {fieldPath: metadata.uid}}
            - name: NativeMonitoring__SourceCommit
              value: {{ $r.source_commit | quote }}
            - name: NativeMonitoring__Phase
              value: {{ $r.phase | quote }}
            - name: NativeMonitoring__ConfigurationId
              value: {{ $.Values.configuration_id | quote }}
            - name: Telemetry__ConnectionString
              value: {{ $r.application_insights_connection_string | quote }}
            - name: Telemetry__ServiceName
              value: "Parchwell.Enrichment"
            - name: Telemetry__ServiceInstanceId
              valueFrom: {fieldRef: {fieldPath: metadata.name}}
            - name: Telemetry__ScenarioId
              value: {{ $.Values.scenario_id | quote }}
            - name: Telemetry__RunId
              value: {{ $r.run_id | quote }}
            - name: PARCHWELL_SOURCE_COMMIT
              value: {{ $r.source_commit | quote }}
            - name: PARCHWELL_JOB_NAME
              value: {{ $job | quote }}
            - name: PARCHWELL_POD_NAME
              valueFrom: {fieldRef: {fieldPath: metadata.name}}
            - name: PARCHWELL_POD_UID
              valueFrom: {fieldRef: {fieldPath: metadata.uid}}
            - name: PARCHWELL_NODE_NAME
              valueFrom: {fieldRef: {fieldPath: spec.nodeName}}
            {{- range $key, $value := dict "RunId" $r.run_id "ScenarioId" $.Values.scenario_id "Phase" $r.phase "RepeatNumber" (printf "%d" (int $r.repeat)) "Role" $role "JobName" $job "SourceCommit" $r.source_commit "NamespaceName" $r.eventhubs.namespace_name "BlobEndpoint" $r.blob.account_url }}
            - name: {{ printf "ConsumerProcessing__%s" $key | quote }}
              value: {{ $value | quote }}
            {{- end }}
            {{- range $key, $path := dict "PodName" "metadata.name" "PodUid" "metadata.uid" "NodeName" "spec.nodeName" }}
            - name: {{ printf "ConsumerProcessing__%s" $key | quote }}
              valueFrom: {fieldRef: {fieldPath: {{ $path }}}}
            {{- end }}
            {{- /* The K04 smoke's trial settings on the subject (plan k04-dns-smoke 3A.6). The schema admits only its four trials. */}}
            {{- with $r.consumer_reconnect }}
            - name: "ConsumerProcessing__BrokerAddressTtlMs"
              value: {{ printf "%d" (int .broker_address_ttl_ms) | quote }}
            - name: "ConsumerProcessing__ConnectionsMaxIdleMs"
              value: {{ printf "%d" (int .connections_max_idle_ms) | quote }}
            - name: "ConsumerProcessing__PauseCount"
              value: {{ printf "%d" (int .pause_count) | quote }}
            - name: "ConsumerProcessing__PauseMs"
              value: {{ printf "%d" (int .pause_ms) | quote }}
            {{- end }}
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

{{- /* One write check before the consumer repeats: the enrichment-consumer identity writes and deletes one probe blob in consumer-record. */ -}}
{{- define "parchwell.consumerStorageCheckJob" -}}
{{- $r := .Values.runtime -}}
{{- $job := include "parchwell.jobName" . -}}
{{- $account := index $r.service_accounts "enrichment-consumer" -}}
{{- if not (include "parchwell.isConsumerScenario" .) }}{{ fail "the consumer storage check requires scenario C01, C02, C03, C04, C06, C07, C10, C14, C18, K02, K03 or K04" }}{{ end -}}
{{- if not (has .Values.configuration_id (list "C0" "C1")) }}{{ fail "the consumer storage check requires configuration C0 or C1" }}{{ end -}}
{{- if ne $r.phase .Values.configuration_id }}{{ fail "phase must equal configuration for the consumer storage check" }}{{ end -}}
{{- if not $r.enrichment_image }}{{ fail "the consumer storage check requires enrichment_image" }}{{ end -}}
{{- if not $account }}{{ fail "the consumer storage check requires the enrichment-consumer service account" }}{{ end -}}
{{- if or (contains " " $r.blob.account_url) (contains "\t" $r.blob.account_url) }}{{ fail "blob account URL must be an HTTPS account-root URI" }}{{ end -}}
apiVersion: batch/v1
kind: Job
metadata:
  name: {{ $job | quote }}
  namespace: parchwell
  labels:
    {{- include "parchwell.labels" . | nindent 4 }}
    parchwell.io/role: "enrichment-consumer"
spec:
  completions: 1
  parallelism: 1
  backoffLimit: 0
  podReplacementPolicy: Failed
  {{- /* Policy value, not a measurement: the longest one attempt may take. It is not tied to the 60 s sleep that consumer_repeat.py adds after a failed attempt. */}}
  activeDeadlineSeconds: 120
  template:
    metadata:
      labels:
        {{- include "parchwell.labels" . | nindent 8 }}
        parchwell.io/role: "enrichment-consumer"
        azure.workload.identity/use: "true"
    spec:
      serviceAccountName: {{ $account.name | quote }}
      automountServiceAccountToken: false
      restartPolicy: Never
      terminationGracePeriodSeconds: {{ $r.bounds.execution.termination_grace_seconds }}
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
        - name: "enrichment-consumer"
          image: {{ $r.enrichment_image | quote }}
          imagePullPolicy: IfNotPresent
          args: ["--consumer-storage-check"]
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: [ALL]
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi
          env:
            {{- range $key, $value := dict "RunId" $r.run_id "Phase" $r.phase "JobName" $job "BlobEndpoint" $r.blob.account_url }}
            - name: {{ printf "ConsumerStorageCheck__%s" $key | quote }}
              value: {{ $value | quote }}
            {{- end }}
            - name: PARCHWELL_JOB_NAME
              value: {{ $job | quote }}
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      volumes:
        - name: tmp
          emptyDir: {}
{{- end -}}
