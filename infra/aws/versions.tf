terraform {
  required_version = ">= 1.10"

  # The state (what Terraform believes exists) lives in a private bucket you make once (README step 3),
  # so losing the CloudShell session cannot orphan the infrastructure. Values are given on `init`.
  backend "s3" {
    key          = "qbank/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "qbank", ManagedBy = "terraform" }
  }
}
