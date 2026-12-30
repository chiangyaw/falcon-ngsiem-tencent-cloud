terraform {
  required_version = ">= 1.6"
  required_providers {
    tencentcloud = {
      source  = "tencentcloudstack/tencentcloud"
      version = ">= 1.81.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = ">= 2.0"
    }
  }
}

# Credentials: TENCENTCLOUD_SECRET_ID / TENCENTCLOUD_SECRET_KEY environment variables.
provider "tencentcloud" {
  region = var.region
}
