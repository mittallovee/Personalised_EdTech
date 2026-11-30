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
  description = "Monthly cost limit that the budget alerts are measured against (alerts at 50%, 80% and 100%)."
  type        = number
  default     = 30
}

variable "instance_type" {
  description = "The one server that runs the containers. t4g.small (2 GB) is the cheapest ARM size the Free plan allows; use t4g.medium (4 GB) on the Paid plan if it is too tight."
  type        = string
  default     = "t4g.small"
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

# --- Service targets (K-13, docs/operations/service-targets.md) ------------------------------------

variable "uptime_check_enabled" {
  description = "Check https://<domain>/health/ready from outside every 30 seconds and email when it fails for 3 minutes. Costs about US$1.50 a month (Route 53 health check with HTTPS)."
  type        = bool
  default     = true
}

variable "uptime_pause_cron" {
  description = "When the uptime check is switched off for the night stop: a few minutes before stop_cron, so the stop is not reported as an outage."
  type        = string
  default     = "cron(55 22 * * ? *)"
}

variable "uptime_resume_cron" {
  description = "When the uptime check is switched back on: some minutes after server_start_cron, once the containers are up."
  type        = string
  default     = "cron(15 8 * * ? *)"
}

# --- Night stop (development and testing: nobody is using it) ---------------------------------------

variable "schedule_enabled" {
  description = "Stop the server and database at night and start them in the morning. The stopped time costs only the disks and the fixed address."
  type        = bool
  default     = true
}

variable "schedule_timezone" {
  type    = string
  default = "Asia/Kolkata"
}

variable "stop_cron" {
  description = "When to stop both (EventBridge cron, in schedule_timezone). Default: 23:00 every day."
  type        = string
  default     = "cron(0 23 * * ? *)"
}

variable "db_start_cron" {
  description = "When to start the database: a little before the server, which needs it. Default 07:45."
  type        = string
  default     = "cron(45 7 * * ? *)"
}

variable "server_start_cron" {
  description = "When to start the server. Default 08:00."
  type        = string
  default     = "cron(0 8 * * ? *)"
}
