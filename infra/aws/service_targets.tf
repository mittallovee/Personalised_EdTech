# Service targets (K-13). docs/operations/service-targets.md writes down what we promise; this file
# measures it and emails var.alert_email (through the same topic as monitoring.tf) when a target is
# at risk. Every alarm can be fired by hand to test the email: see that document, section 4.

# --- 1. Uptime: an outside check of /health/ready -------------------------------------------------
# Route 53 health checkers in three regions call the site over HTTPS every 30 seconds. /health/ready
# answers 200 only when the API reaches the database and the migrations are current (503 otherwise),
# so this checks the whole path: DNS, Caddy, web, API and database.

resource "aws_route53_health_check" "site" {
  count             = var.uptime_check_enabled ? 1 : 0
  fqdn              = local.domain
  type              = "HTTPS"
  port              = 443
  resource_path     = "/health/ready"
  request_interval  = 30
  failure_threshold = 3
  # Three checker regions (the fewest allowed) keep the extra load on the small server low.
  regions = ["us-east-1", "eu-west-1", "ap-southeast-1"]
  tags    = { Name = "qbank-site" }

  # The night stop switches the check off and on (below); that is not drift.
  lifecycle {
    ignore_changes = [disabled]
  }
}

locals {
  # The uptime alarm must email through a topic in us-east-1: reuse the main one when it is there.
  same_region       = var.region == "us-east-1"
  uptime_topic_arns = local.same_region ? [aws_sns_topic.alerts.arn] : aws_sns_topic.alerts_us_east_1[*].arn
}

resource "aws_sns_topic" "alerts_us_east_1" {
  count    = var.uptime_check_enabled && !local.same_region ? 1 : 0
  provider = aws.us_east_1
  name     = "qbank-alerts"
}

resource "aws_sns_topic_subscription" "email_us_east_1" {
  count     = length(aws_sns_topic.alerts_us_east_1)
  provider  = aws.us_east_1
  topic_arn = aws_sns_topic.alerts_us_east_1[0].arn
  protocol  = "email"
  endpoint  = var.alert_email # a second confirmation email, only when var.region is not us-east-1
}

resource "aws_cloudwatch_metric_alarm" "site_down" {
  count               = var.uptime_check_enabled ? 1 : 0
  provider            = aws.us_east_1
  alarm_name          = "qbank-site-down"
  alarm_description   = "K-13 availability: /health/ready has failed from outside for 3 minutes. Runbook: docs/operations/service-targets.md."
  namespace           = "AWS/Route53"
  metric_name         = "HealthCheckStatus"
  dimensions          = { HealthCheckId = aws_route53_health_check.site[0].id }
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "notBreaching" # a switched-off check (night stop) is not an outage
  alarm_actions       = local.uptime_topic_arns
  ok_actions          = local.uptime_topic_arns
}

# Night stop: switch the check off before the server stops and on again after it starts. A check that
# is off counts as healthy, so the stop is not reported; if the site is still down when the check comes
# back on, the alarm goes from OK to ALARM and the email is sent.
resource "aws_iam_role_policy" "scheduler_uptime" {
  count = var.schedule_enabled && var.uptime_check_enabled ? 1 : 0
  name  = "qbank-uptime-pause"
  role  = aws_iam_role.scheduler[0].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "route53:UpdateHealthCheck"
      Resource = aws_route53_health_check.site[0].arn
    }]
  })
}

locals {
  # Filtered by a plain condition, as in schedule.tf (a conditional between differently shaped
  # objects fails at plan time).
  uptime_switches = {
    for name, switch in {
      pause-uptime  = { cron = var.uptime_pause_cron, disabled = true }
      resume-uptime = { cron = var.uptime_resume_cron, disabled = false }
    } : name => switch if var.schedule_enabled && var.uptime_check_enabled
  }
}

resource "aws_scheduler_schedule" "uptime" {
  for_each                     = local.uptime_switches
  name                         = "qbank-${each.key}"
  schedule_expression          = each.value.cron
  schedule_expression_timezone = var.schedule_timezone
  flexible_time_window {
    mode = "OFF"
  }
  target {
    arn      = "arn:aws:scheduler:::aws-sdk:route53:updateHealthCheck"
    role_arn = aws_iam_role.scheduler[0].arn
    input    = jsonencode({ HealthCheckId = aws_route53_health_check.site[0].id, Disabled = each.value.disabled })
  }
}

# --- 2. Errors and speed, counted from the application's own log lines ----------------------------
# The containers log one JSON line per request ("request_completed", with status and duration_ms) to
# the /qbank/app log group. Metric filters turn matching lines into counts; they cost nothing to run.
# tests/unit/test_aws_service_targets.py checks these patterns against real log lines from the API.

locals {
  log_metrics = {
    ApiRequests        = "{ $.event = \"request_completed\" }"
    ApiServerErrors    = "{ $.event = \"request_completed\" && $.status >= 500 }"
    ApiSlowRequests    = "{ $.event = \"request_completed\" && $.duration_ms > 2000 }"
    BackgroundFailures = "{ $.event = \"job_failed\" || $.event = \"worker_poll_failed\" }"
  }
}

resource "aws_cloudwatch_log_metric_filter" "app" {
  for_each       = local.log_metrics
  name           = "qbank-${each.key}"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = each.value
  metric_transformation {
    name          = each.key
    namespace     = "QBank"
    value         = "1"
    default_value = "0"
    unit          = "Count"
  }
}

locals {
  log_alarms = {
    api-server-errors = {
      metric = "ApiServerErrors", period = 600, threshold = 5
      about  = "K-13 errors: 5 or more requests ended in a server error (5xx) within 10 minutes."
    }
    api-slow = {
      metric = "ApiSlowRequests", period = 900, threshold = 20
      about  = "K-13 speed: 20 or more requests took longer than 2 seconds within 15 minutes."
    }
    background-failures = {
      metric = "BackgroundFailures", period = 900, threshold = 1
      about  = "K-13 background work: a job failed for good (all attempts used) or the worker cannot poll."
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "app" {
  for_each            = local.log_alarms
  alarm_name          = "qbank-${each.key}"
  alarm_description   = "${each.value.about} Runbook: docs/operations/service-targets.md."
  namespace           = "QBank"
  metric_name         = each.value.metric
  statistic           = "Sum"
  period              = each.value.period
  evaluation_periods  = 1
  threshold           = each.value.threshold
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching" # no lines (night stop, quiet day) means nothing went wrong
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]
  depends_on          = [aws_cloudwatch_log_metric_filter.app]
}

# --- 3. One dashboard for all of it ----------------------------------------------------------------

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "qbank"
  dashboard_body = jsonencode({
    widgets = concat(
      [for check in aws_route53_health_check.site : { # none when the uptime check is off
        type = "metric", width = 12, height = 6
        properties = {
          title   = "Site up (1) or down (0), from outside", region = "us-east-1", stat = "Minimum", period = 60
          metrics = [["AWS/Route53", "HealthCheckStatus", "HealthCheckId", check.id]]
        }
      }],
      [
        {
          type = "metric", width = 12, height = 6
          properties = {
            title   = "Requests, server errors and slow requests (per 5 minutes)", region = var.region, stat = "Sum", period = 300
            metrics = [["QBank", "ApiRequests"], ["QBank", "ApiServerErrors"], ["QBank", "ApiSlowRequests"]]
          }
        },
        {
          type = "metric", width = 12, height = 6
          properties = {
            title   = "Background jobs failed for good", region = var.region, stat = "Sum", period = 300
            metrics = [["QBank", "BackgroundFailures"]]
          }
        },
        {
          type = "metric", width = 12, height = 6
          properties = {
            title = "CPU: server and database (%)", region = var.region, stat = "Average", period = 300
            metrics = [
              ["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.server.id],
              ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", aws_db_instance.main.identifier],
            ]
          }
        },
        {
          type = "metric", width = 12, height = 6
          properties = {
            title = "Database free storage (bytes) and connections", region = var.region, stat = "Minimum", period = 300
            metrics = [
              ["AWS/RDS", "FreeStorageSpace", "DBInstanceIdentifier", aws_db_instance.main.identifier],
              ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", aws_db_instance.main.identifier, { stat = "Maximum", yAxis = "right" }],
            ]
          }
        },
        {
          type = "log", width = 24, height = 6
          properties = {
            title = "Latest server errors and failed jobs", region = var.region, view = "table"
            query = "SOURCE '${aws_cloudwatch_log_group.app.name}' | fields @timestamp, service, event, route, status, request_id, job_type, error | filter (event = 'request_completed' and status >= 500) or event = 'job_failed' or event = 'worker_poll_failed' or event = 'unhandled_error' | sort @timestamp desc | limit 50"
          }
        },
      ],
    )
  })
}
