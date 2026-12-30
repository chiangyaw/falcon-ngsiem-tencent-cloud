variable "region" {
  type        = string
  description = "Tencent Cloud region for the CLS topic and the function, e.g. ap-singapore."
}

variable "name_prefix" {
  type        = string
  description = "Prefix for every resource name. Lowercase letters, digits, hyphens."
  default     = "falcon-ngsiem"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.name_prefix))
    error_message = "name_prefix: 3-21 chars, lowercase letters, digits, hyphens, starting with a letter."
  }
}

variable "falcon_hec_url" {
  type        = string
  description = "NG-SIEM HEC ingest URL, ending in /services/collector."

  validation {
    condition     = can(regex("^https://.+/services/collector$", var.falcon_hec_url))
    error_message = "falcon_hec_url must be https://... ending in /services/collector."
  }
}

variable "falcon_hec_api_key" {
  type        = string
  description = "NG-SIEM HEC API key (Bearer token)."
  sensitive   = true
}

variable "create_audit_track" {
  type        = bool
  description = "Create a CloudAudit track that delivers to the CLS topic. Set false to forward only what you write to the topic yourself."
  default     = true
}

variable "audit_action_type" {
  type        = string
  description = "CloudAudit events to record: \"*\" (read and write), \"Write\", or \"Read\"."
  default     = "*"

  validation {
    condition     = contains(["*", "Write", "Read"], var.audit_action_type)
    error_message = "audit_action_type must be *, Write, or Read."
  }
}

variable "retention_days" {
  type        = number
  description = "CLS topic retention in days."
  default     = 7
}

variable "tags" {
  type        = map(string)
  description = "Extra tags for taggable resources."
  default     = {}
}
