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

# --- Night stop: off. The owner asks for the server to be started and stopped (ADR-0025, 2026-12-25) -----

variable "schedule_enabled" {
  description = "Stop the server and database on a timer at night and start them in the morning. Off: they run until someone stops them. The stopped time costs only the disks and the fixed address."
  type        = bool
  default     = false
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

# --- Uptime check and alarms (K-13) --------------------------------------------------------------------

variable "uptime_check_enabled" {
  description = "A Route 53 health check calls https://<site>/health/ready every 30 s from outside AWS and emails you when it fails. About US$2 a month. Needs region us-east-1 (where Route 53 reports its metric)."
  type        = bool
  default     = true
}

variable "alarms_off_cron" {
  description = "Silence the uptime alarm shortly before the nightly stop (the site is down on purpose then). Default 22:55."
  type        = string
  default     = "cron(55 22 * * ? *)"
}

variable "alarms_on_cron" {
  description = "Switch it on again once the server has had time to start. Default 08:20."
  type        = string
  default     = "cron(20 8 * * ? *)"
}

variable "alarms_reset_cron" {
  description = "A minute after the alarm is switched on, its state is reset to OK, so a site that is still down then raises the alarm (an alarm already in ALARM would otherwise stay silent). Default 08:21."
  type        = string
  default     = "cron(21 8 * * ? *)"
}

variable "app_error_threshold" {
  description = "Alarm when the application logs at least this many errors in 5 minutes."
  type        = number
  default     = 5
}

variable "slow_request_threshold" {
  description = "Alarm when at least this many requests take over 2 seconds in 15 minutes."
  type        = number
  default     = 20
}
