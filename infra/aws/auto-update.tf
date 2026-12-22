# M14 14k. State Manager installs the units on the running host. First-boot
# user data is intentionally ignored on an existing instance (ec2.tf).
variable "auto_update_enabled" {
  description = "Install nightly main deployments after the first manual deploy."
  type        = bool
  default     = false
}

variable "auto_update_utc" {
  description = "Nightly UTC start, 22:00 through 22:49 (03:30 through 04:19 in India)."
  type        = string
  default     = "22:00"

  validation {
    condition     = can(regex("^22:[0-4][0-9]$", var.auto_update_utc))
    error_message = "Choose 22:00 through 22:49 UTC to leave room for jitter and catch-up."
  }
}

# Deleting an association leaves installed units behind. Removing this time
# also closes the gate in deploy.sh, even if the machine was offline at apply.
resource "aws_ssm_parameter" "auto_update" {
  count = var.auto_update_enabled ? 1 : 0
  name  = "/qbank/auto_update_utc"
  type  = "String"
  value = var.auto_update_utc

  lifecycle {
    precondition {
      condition     = !var.schedule_enabled && var.repo_branch == "main"
      error_message = "Nightly deploys need repo_branch = main and schedule_enabled = false. Keeping EC2 and RDS on costs more."
    }
  }
}

locals {
  # Quoted heredocs keep the instance shell from expanding script variables.
  install_update = <<-SH
    set -eu
    # Require the manual bootstrap before enabling an unattended deploy.
    grep -Fq -- '--nightly' /opt/qbank/deploy.sh
    cd /etc/systemd/system
    cat > qbank-update.service <<'UNIT'
    ${chomp(file("${path.module}/qbank-update.service"))}
    UNIT
    cat > qbank-update.timer <<'UNIT'
    ${chomp(templatefile("${path.module}/qbank-update.timer.tftpl", { utc = var.auto_update_utc }))}
    UNIT
    cat > /opt/qbank/update-result.sh <<'SCRIPT'
    ${chomp(file("${path.module}/update-result.sh"))}
    SCRIPT
    systemctl daemon-reload
    systemctl enable qbank-update.timer
    systemctl restart qbank-update.timer
  SH
}

resource "aws_ssm_document" "auto_update" {
  count         = var.auto_update_enabled ? 1 : 0
  name          = "qbank-install-auto-update"
  document_type = "Command"
  content = jsonencode({
    schemaVersion = "2.2"
    mainSteps = [{
      action = "aws:runShellScript"
      name   = "installTimer"
      inputs = { runCommand = [local.install_update] }
    }]
  })
}

resource "aws_ssm_association" "auto_update" {
  count            = var.auto_update_enabled ? 1 : 0
  name             = aws_ssm_document.auto_update[0].name
  document_version = aws_ssm_document.auto_update[0].latest_version
  depends_on       = [aws_ssm_parameter.auto_update]

  targets {
    key    = "tag:Name"
    values = [aws_instance.server.tags["Name"]]
  }
}
