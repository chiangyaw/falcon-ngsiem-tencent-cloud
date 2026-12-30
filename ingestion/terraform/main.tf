# Tencent Cloud CloudAudit -> CLS topic -> SCF (CLS Function Processing) -> Falcon NG-SIEM HEC

locals {
  function = "${var.name_prefix}-cls-to-falcon"
  tags     = merge({ "managed-by" = "terraform", "purpose" = "falcon-ngsiem" }, var.tags)
}

# ---------------------------------------------------------------------------
# CLS logset, topic and index
# ---------------------------------------------------------------------------

resource "tencentcloud_cls_logset" "this" {
  logset_name = "${var.name_prefix}-audit"
}

resource "tencentcloud_cls_topic" "audit" {
  logset_id    = tencentcloud_cls_logset.this.id
  topic_name   = "${var.name_prefix}-cloudaudit"
  period       = var.retention_days
  storage_type = "hot"
  describes    = "CloudAudit events forwarded to Falcon NG-SIEM"

  partition_count      = 1
  auto_split           = true
  max_split_partitions = 10

  tags = local.tags
}

resource "tencentcloud_cls_index" "audit" {
  topic_id = tencentcloud_cls_topic.audit.id
  status   = true

  rule {
    full_text {
      case_sensitive = false
      tokenizer      = "@&?|#()=',;:<>[]{}/ \\n\\t\\r\\"
      contain_z_h    = true
    }
    dynamic_index {
      status = true
    }
  }

  # Dynamic indexing adds a key-value field for every new log field CLS sees,
  # so the live rule always drifts from this config.
  lifecycle {
    ignore_changes = [rule]
  }
}

# ---------------------------------------------------------------------------
# CloudAudit track -> CLS topic
# ---------------------------------------------------------------------------

resource "tencentcloud_audit_track" "this" {
  count = var.create_audit_track ? 1 : 0

  name          = replace("${var.name_prefix}track", "-", "")
  action_type   = var.audit_action_type
  resource_type = "*"
  event_names   = ["*"]
  status        = 1

  storage {
    storage_type   = "cls"
    storage_region = var.region
    storage_name   = tencentcloud_cls_topic.audit.id
    storage_prefix = var.name_prefix
  }
}

# ---------------------------------------------------------------------------
# SCF forwarder
# ---------------------------------------------------------------------------

data "archive_file" "handler" {
  type        = "zip"
  source_file = "${path.module}/function/index.py"
  output_path = "${path.module}/function/handler.zip"
}

resource "tencentcloud_scf_function" "forwarder" {
  name        = local.function
  namespace   = "default"
  description = "Forward CloudAudit events from CLS to Falcon NG-SIEM HEC"
  runtime     = "Python3.9"
  handler     = "index.main_handler"
  timeout     = 60
  mem_size    = 128
  func_type   = "Event"
  zip_file    = data.archive_file.handler.output_path

  # The HEC key is visible to anyone who can read this function's configuration.
  # For production, keep it in Secrets Manager (SSM) and read it at runtime.
  environment = {
    FALCON_HEC_URL     = var.falcon_hec_url
    FALCON_HEC_API_KEY = var.falcon_hec_api_key
  }

  enable_public_net = true
  tags              = local.tags

  depends_on = [tencentcloud_cls_index.audit]
}

# The CLS -> SCF delivery (CLS "Function Processing") is not a Terraform resource.
# Create it in the console after apply: see docs/deploy.md, step 4.
