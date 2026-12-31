{{- define "parchwell.labels" -}}
app.kubernetes.io/name: parchwell
app.kubernetes.io/instance: {{ .Values.runtime.run_id | quote }}
{{- end -}}
{{- define "parchwell.role" -}}
{{- $r := .Values.runtime -}}
{{- if eq $r.mode "single-action" -}}{{ $r.action_role }}
{{- else if eq $r.mode "single-action-seed" -}}enrichment-consumer
{{- else if has $r.mode (list "loadgen" "loadgen2" "loadgen-restart" "loadgen-successor") -}}loadgen
{{- else -}}verifier{{- end -}}
{{- end -}}
{{- define "parchwell.worker" -}}
{{- if eq .Values.runtime.mode "single-action-seed" -}}enrichment
{{- else if has .Values.runtime.mode (list "single-action" "loadgen") -}}loadgen{{- else -}}verifier{{- end -}}
{{- end -}}
{{- define "parchwell.jobName" -}}
{{- $r := .Values.runtime -}}{{- $phase := lower $r.phase -}}
{{- if eq $r.mode "single-action-seed" -}}{{ printf "%s-f04-seed" $r.run_id }}
{{- else if eq $r.mode "single-action" -}}{{ printf "%s-%s-%s-single" $r.run_id (lower .Values.scenario_id) (lower .Values.configuration_id) }}
{{- else if eq $r.mode "idle-observation-judge" -}}{{ printf "%s-idle-judge" $r.run_id }}
{{- else if eq $r.mode "idle-observation" -}}{{ printf "%s-%s-%s-idle" $r.run_id (lower .Values.scenario_id) (lower .Values.configuration_id) }}
{{- else if eq $r.mode "single-action-judge" -}}{{ printf "%s-%s-%s-single-judge" $r.run_id (lower .Values.scenario_id) (lower .Values.configuration_id) }}
{{- else if has $r.mode (list "b10-sweep-line" "b10-sweep" "b10-final-sweep") -}}{{ printf "%s-%s-%s" $r.run_id $phase $r.mode }}
{{- else if eq $r.mode "consumer-storage-check" -}}{{ printf "%s-%s-storage-check-a%d" $r.run_id $phase (int $r.repeat) }}
{{- else if eq $r.mode "judge" -}}{{ printf "%s-%s-judge" $r.run_id $phase }}{{- else -}}{{ printf "%s-%s-r%d-%s" $r.run_id $phase (int $r.repeat) $r.mode }}{{- end -}}
{{- end -}}
{{- define "parchwell.repeatPrefix" -}}{{ printf "%s/%s/r%d/" .Values.runtime.run_id .Values.runtime.phase (int .Values.runtime.repeat) }}{{- end -}}
{{- define "parchwell.phasePrefix" -}}{{ printf "%s/%s/" .Values.runtime.run_id .Values.runtime.phase }}{{- end -}}
{{- define "parchwell.envValue" -}}{{- if kindIs "float64" . -}}{{ printf "%.0f" . }}{{- else -}}{{ printf "%v" . }}{{- end -}}{{- end -}}
{{- define "parchwell.validateSingleAction" -}}
{{- $r := .Values.runtime -}}
{{- $actions := dict
  "B01" (dict "C0" "loadgen" "C1" "loadgen")
  "B03" (dict "C1" "loadgen" "C2" "loadgen" "C3" "loadgen" "C4" "loadgen")
  "B05" (dict "C1" "loadgen")
  "C08" (dict "C0" "probe" "C1" "probe")
  "C12" (dict "C1" "probe" "C2" "probe")
  "F04" (dict "C0" "loadgen" "C1" "loadgen" "C2" "probe" "C3" "loadgen" "C4" "probe") -}}
{{- $configurations := get $actions .Values.scenario_id | default dict -}}
{{- $expected := get $configurations .Values.configuration_id -}}
{{- if eq $r.mode "single-action-judge" -}}{{ $expected = ternary "verifier" "" (ne $expected "") }}
{{- else if eq $r.mode "single-action-seed" -}}{{ $expected = ternary "enrichment-consumer" "" (and (eq .Values.scenario_id "F04") (eq .Values.configuration_id "C2")) }}{{ end -}}
{{- if or (ne $r.phase .Values.configuration_id) (eq $expected "") (ne $r.action_role $expected) -}}
{{- fail "single-action mode/item/configuration/role mismatch" -}}
{{- end -}}
{{- end -}}

{{- define "parchwell.validateSeedReceipt" -}}
{{- $r := .Values.runtime -}}
{{- $needs := and (not $r.image_smoke) (eq $r.mode "single-action-judge") (eq .Values.scenario_id "F04") -}}
{{- if $needs -}}
{{- if ne ($r.seed_receipt_configmap | default "") (printf "%s-f04-seed-receipt" $r.run_id) -}}{{ fail "live F04 judge requires exact seed_receipt_configmap" }}{{- end -}}
{{- else if $r.seed_receipt_configmap -}}{{ fail "seed_receipt_configmap only permitted for live F04 judge" }}{{- end -}}
{{- end -}}

{{- define "parchwell.registry" -}}
{{- .Files.Get "scenario-registry.json" -}}
{{- end -}}

{{- define "parchwell.validateScenarioRegistry" -}}
{{- $registry := include "parchwell.registry" . | mustFromJson -}}
{{- $scenarios := $registry.scenarios -}}
{{- $id := .Values.scenario_id -}}
{{- if not (hasKey $scenarios $id) -}}
{{- fail (printf "unknown scenario_id in scenario-registry.json: %s" $id) -}}
{{- end -}}
{{- $entry := index $scenarios $id -}}
{{- $kind := $entry.chart_kind -}}
{{- $r := .Values.runtime -}}
{{- $mode := $r.mode -}}
{{- $accounts := $r.service_accounts | default dict -}}
{{- $consumerModes := list "consumer-subject" "consumer-witness" "consumer-zombie" "consumer-overlap" "consumer-storage-check" -}}
{{- $allowedConsumerModes := list "start-line" "loadgen" "verify" "judge" "consumer-subject" "consumer-witness" "consumer-zombie" "consumer-overlap" "consumer-storage-check" -}}
{{- $singleActionModes := list "single-action" "single-action-judge" "single-action-seed" -}}
{{- $idleModes := list "idle-observation" "idle-observation-judge" -}}
{{- $probeV2Modes := list "single-action-v2" "single-action-v2-judge" -}}
{{- $anySingleActionModes := list "single-action" "single-action-judge" "single-action-seed" "single-action-v2" "single-action-v2-judge" -}}
{{- if eq $kind "consumer" -}}
{{- if not $r.enrichment_image }}{{ fail "consumer scenario requires runtime.enrichment_image" }}{{ end -}}
{{- if not (and (hasKey $accounts "loadgen") (hasKey $accounts "verifier") (hasKey $accounts "enrichment-consumer") (not (hasKey $accounts "probe"))) }}{{ fail "consumer scenario requires loadgen, verifier, and enrichment-consumer service accounts without probe" }}{{ end -}}
{{- if not (has $mode $allowedConsumerModes) }}{{ fail (printf "consumer scenario %s rejects mode %s" $id $mode) }}{{ end -}}
{{- if not (or (and (eq .Values.configuration_id "C0") (eq $r.phase "C0")) (and (eq .Values.configuration_id "C1") (eq $r.phase "C1"))) }}{{ fail (printf "consumer scenario %s requires (C0,C0) or (C1,C1)" $id) }}{{ end -}}
{{- else -}}
{{- if has $mode $consumerModes }}{{ fail (printf "non-consumer scenario %s rejects mode %s" $id $mode) }}{{ end -}}
{{- if and (not (has $mode $anySingleActionModes)) (hasKey $accounts "enrichment-consumer") }}{{ fail (printf "non-consumer scenario %s rejects enrichment-consumer service account in mode %s" $id $mode) }}{{ end -}}
{{- if eq $kind "single-action" -}}
{{- if not (has $mode $singleActionModes) }}{{ fail (printf "single-action scenario %s rejects mode %s" $id $mode) }}{{ end -}}
{{- else if eq $kind "idle-observation" -}}
{{- if not (has $mode $idleModes) }}{{ fail (printf "idle-observation scenario %s rejects mode %s" $id $mode) }}{{ end -}}
{{- else if eq $kind "probe-v2" -}}
{{- if not (has $mode $probeV2Modes) }}{{ fail (printf "probe-v2 scenario %s rejects mode %s" $id $mode) }}{{ end -}}
{{- else -}}
{{- if or (has $mode $anySingleActionModes) (has $mode $idleModes) (has $mode $consumerModes) }}{{ fail (printf "%s scenario %s rejects mode %s" $kind $id $mode) }}{{ end -}}
{{- end -}}
{{- end -}}
{{- end -}}
