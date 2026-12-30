output "cls_topic_id" {
  description = "CLS topic receiving CloudAudit events. Enable Function Processing on it (docs/deploy.md step 4)."
  value       = tencentcloud_cls_topic.audit.id
}

output "cls_logset_id" {
  value = tencentcloud_cls_logset.this.id
}

output "function_name" {
  value = tencentcloud_scf_function.forwarder.name
}

output "audit_track_id" {
  value = try(tencentcloud_audit_track.this[0].id, null)
}

output "egress_test" {
  description = "Invoke once after apply to prove the function can reach Falcon."
  value       = "python3 tools/scf_invoke.py --region ${var.region} --function ${tencentcloud_scf_function.forwarder.name} --egress-test"
}
