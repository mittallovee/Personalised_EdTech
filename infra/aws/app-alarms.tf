# Errors the application itself reports. The API writes one JSON line per event (structlog) and Docker sends the
# lines to the CloudWatch log group /qbank/app, so a filter can count the bad ones.

resource "aws_cloudwatch_log_metric_filter" "app_errors" {
  name           = "qbank-app-errors"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "{ ($.level = \"error\") || ($.level = \"critical\") }"
  metric_transformation {
    name          = "AppErrors"
    namespace     = "Qbank"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_log_metric_filter" "http_5xx" {
  name           = "qbank-http-5xx"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "{ ($.event = \"request_completed\") && ($.status >= 500) }"
  metric_transformation {
    name          = "Http5xx"
    namespace     = "Qbank"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_metric_alarm" "app_errors" {
  alarm_name          = "qbank-app-errors"
  alarm_description   = "The application logged at least ${var.app_error_threshold} errors in 5 minutes. Look in CloudWatch, Log groups, /qbank/app."
  namespace           = "Qbank"
  metric_name         = "AppErrors"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = var.app_error_threshold
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "http_5xx" {
  alarm_name          = "qbank-http-5xx"
  alarm_description   = "At least ${var.app_error_threshold} requests failed with a server error in 5 minutes."
  namespace           = "Qbank"
  metric_name         = "Http5xx"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = var.app_error_threshold
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

# Two things the error alarms above do not see. A request that is slow but succeeds logs no error. A background job
# that has used up all its attempts is logged as a warning ("job_failed"), not an error: retries are expected, so
# only the final failure is worth an email.
resource "aws_cloudwatch_log_metric_filter" "slow_requests" {
  name           = "qbank-slow-requests"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "{ ($.event = \"request_completed\") && ($.duration_ms > 2000) }"
  metric_transformation {
    name          = "SlowRequests"
    namespace     = "Qbank"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_log_metric_filter" "jobs_failed" {
  name           = "qbank-jobs-failed"
  log_group_name = aws_cloudwatch_log_group.app.name
  pattern        = "{ $.event = \"job_failed\" }"
  metric_transformation {
    name          = "JobsFailed"
    namespace     = "Qbank"
    value         = "1"
    default_value = "0"
  }
}

resource "aws_cloudwatch_metric_alarm" "slow_requests" {
  alarm_name          = "qbank-slow-requests"
  alarm_description   = "At least ${var.slow_request_threshold} requests took over 2 seconds in 15 minutes. Is the server or database CPU high too?"
  namespace           = "Qbank"
  metric_name         = "SlowRequests"
  statistic           = "Sum"
  period              = 900
  evaluation_periods  = 1
  threshold           = var.slow_request_threshold
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "jobs_failed" {
  alarm_name          = "qbank-jobs-failed"
  alarm_description   = "A background job failed after all its attempts. Logs Insights on /qbank/app: filter event = 'job_failed'."
  namespace           = "Qbank"
  metric_name         = "JobsFailed"
  statistic           = "Sum"
  period              = 900
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

# One page to look at (the first three dashboards in an account are free).
resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "qbank"
  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric", x = 0, y = 0, width = 12, height = 6
        properties = {
          title   = "Server CPU %", region = var.region, stat = "Average", period = 300
          metrics = [["AWS/EC2", "CPUUtilization", "InstanceId", aws_instance.server.id]]
        }
      },
      {
        type = "metric", x = 12, y = 0, width = 12, height = 6
        properties = {
          title = "Database CPU % and connections", region = var.region, stat = "Average", period = 300
          metrics = [
            ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", aws_db_instance.main.identifier],
            ["AWS/RDS", "DatabaseConnections", "DBInstanceIdentifier", aws_db_instance.main.identifier, { yAxis = "right" }],
          ]
        }
      },
      {
        type = "metric", x = 0, y = 6, width = 12, height = 6
        properties = {
          title   = "Errors, failed and slow requests, failed jobs (5 min)", region = var.region, stat = "Sum", period = 300
          metrics = [["Qbank", "AppErrors"], ["Qbank", "Http5xx"], ["Qbank", "SlowRequests"], ["Qbank", "JobsFailed"]]
        }
      },
      {
        type = "metric", x = 12, y = 6, width = 12, height = 6
        properties = {
          title   = "Database free storage (bytes)", region = var.region, stat = "Minimum", period = 300
          metrics = [["AWS/RDS", "FreeStorageSpace", "DBInstanceIdentifier", aws_db_instance.main.identifier]]
        }
      },
      {
        type = "alarm", x = 0, y = 12, width = 24, height = 4
        properties = {
          title = "Alarms"
          alarms = concat(
            [
              aws_cloudwatch_metric_alarm.server_down.arn,
              aws_cloudwatch_metric_alarm.server_cpu.arn,
              aws_cloudwatch_metric_alarm.database_storage.arn,
              aws_cloudwatch_metric_alarm.database_cpu.arn,
              aws_cloudwatch_metric_alarm.app_errors.arn,
              aws_cloudwatch_metric_alarm.http_5xx.arn,
              aws_cloudwatch_metric_alarm.slow_requests.arn,
              aws_cloudwatch_metric_alarm.jobs_failed.arn,
            ],
            aws_cloudwatch_metric_alarm.site_down[*].arn,
          )
        }
      },
    ]
  })
}
