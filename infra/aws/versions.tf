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

# The uptime check's metric exists only in us-east-1 (Route 53 is global), so its alarm lives there
# whatever var.region is (service_targets.tf).
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"
  default_tags {
    tags = { Project = "qbank", ManagedBy = "terraform" }
  }
}
