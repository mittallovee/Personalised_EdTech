variable "region" {
  description = "AWS region. us-east-1 is the cheapest; ap-south-1 (Mumbai) answers faster for faculty in India for about US$7 a month more (ADR-0025). Changing it later means moving the database."
  type        = string
  default     = "us-east-1"
}

variable "alert_email" {
  description = "Where budget and alarm emails go. Required; give it on the command line or in a terraform.tfvars file, which is never committed."
  type        = string
}

variable "budget_limit_usd" {
  description = "Monthly cost limit that the budget alerts are measured against."
  type        = number
  default     = 60
}

variable "instance_type" {
  description = "The one server that runs the containers. ARM (t4g) is the cheapest."
  type        = string
  default     = "t4g.medium"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_storage_gb" {
  type    = number
  default = 20
}

variable "domain_name" {
  description = "Your own domain for the site (point its A record at the server address shown after apply). Empty: use <address>.sslip.io, which works with no domain but shares a certificate quota with everyone else who does."
  type        = string
  default     = ""
}

variable "repo_url" {
  description = "Where the server fetches the code from."
  type        = string
  default     = "https://github.com/mittallovee/Personalised_EdTech.git"
}

variable "repo_branch" {
  description = "The branch the server deploys. Use main once this work is merged; deploy.sh reads it from /etc/qbank/settings on the server."
  type        = string
  default     = "claude/nice-pascal-k23lo3"
}
