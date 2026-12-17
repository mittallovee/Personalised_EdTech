# Night stop (ADR-0025, development use). EventBridge Scheduler calls the stop and start APIs on a
# timer; it costs nothing at this size. The server keeps its public address while stopped (Elastic IP),
# and RDS would start itself after 7 days stopped, which a nightly stop never reaches.

data "aws_iam_policy_document" "scheduler_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "scheduler" {
  count              = var.schedule_enabled ? 1 : 0
  name               = "qbank-night-stop"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume.json
}

data "aws_iam_policy_document" "scheduler" {
  statement {
    actions   = ["ec2:StartInstances", "ec2:StopInstances"]
    resources = [aws_instance.server.arn]
  }
  statement {
    actions   = ["rds:StartDBInstance", "rds:StopDBInstance"]
    resources = [aws_db_instance.main.arn]
  }
  dynamic "statement" {
    for_each = local.uptime_enabled ? [1] : []
    content {
      actions   = ["cloudwatch:EnableAlarmActions", "cloudwatch:DisableAlarmActions", "cloudwatch:SetAlarmState"]
      resources = aws_cloudwatch_metric_alarm.site_down[*].arn
    }
  }
}

resource "aws_iam_role_policy" "scheduler" {
  count  = var.schedule_enabled ? 1 : 0
  name   = "qbank-night-stop"
  role   = aws_iam_role.scheduler[0].id
  policy = data.aws_iam_policy_document.scheduler.json
}

locals {
  # Every value has the same shape (the input is JSON text), so the map can be filtered by a plain
  # condition: a conditional between two differently shaped objects fails when the plan is made.
  all_actions = {
    stop-server  = { cron = var.stop_cron, api = "ec2:stopInstances", input = jsonencode({ InstanceIds = [aws_instance.server.id] }) }
    stop-db      = { cron = var.stop_cron, api = "rds:stopDBInstance", input = jsonencode({ DbInstanceIdentifier = aws_db_instance.main.identifier }) }
    start-db     = { cron = var.db_start_cron, api = "rds:startDBInstance", input = jsonencode({ DbInstanceIdentifier = aws_db_instance.main.identifier }) }
    start-server = { cron = var.server_start_cron, api = "ec2:startInstances", input = jsonencode({ InstanceIds = [aws_instance.server.id] }) }
  }
  # The uptime alarm is silenced shortly before the stop and switched on again after the start, so the planned
  # night is not reported as an outage. Its state is then reset to OK: an alarm already in ALARM sends nothing
  # when its actions are re-enabled, so a site still down in the morning would otherwise stay silent.
  all_alarm_actions = {
    alarms-off   = { cron = var.alarms_off_cron, api = "cloudwatch:disableAlarmActions", input = jsonencode({ AlarmNames = ["qbank-site-down"] }) }
    alarms-on    = { cron = var.alarms_on_cron, api = "cloudwatch:enableAlarmActions", input = jsonencode({ AlarmNames = ["qbank-site-down"] }) }
    alarms-reset = { cron = var.alarms_reset_cron, api = "cloudwatch:setAlarmState", input = jsonencode({ AlarmName = "qbank-site-down", StateValue = "OK", StateReason = "Reset after the nightly stop" }) }
  }
  alarm_actions = { for name, action in local.all_alarm_actions : name => action if local.uptime_enabled }
  actions       = { for name, action in merge(local.all_actions, local.alarm_actions) : name => action if var.schedule_enabled }
}

resource "aws_scheduler_schedule" "night" {
  for_each                     = local.actions
  name                         = "qbank-${each.key}"
  schedule_expression          = each.value.cron
  schedule_expression_timezone = var.schedule_timezone
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = "arn:aws:scheduler:::aws-sdk:${each.value.api}"
    role_arn = aws_iam_role.scheduler[0].arn
    input    = each.value.input
  }
}
