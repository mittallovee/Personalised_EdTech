# Is the site answering? A Route 53 health check calls /health/ready over HTTPS from several places
# outside AWS. Its status is a CloudWatch metric (only in us-east-1), which raises an alarm that emails you.

locals {
  uptime_enabled = var.uptime_check_enabled && var.region == "us-east-1"
}

resource "aws_route53_health_check" "site" {
  count             = local.uptime_enabled ? 1 : 0
  type              = "HTTPS"
  fqdn              = local.domain
  port              = 443
  resource_path     = "/health/ready"
  request_interval  = 30
  failure_threshold = 3
  measure_latency   = false
  tags              = { Name = "qbank-site" }
}

resource "aws_cloudwatch_metric_alarm" "site_down" {
  count               = local.uptime_enabled ? 1 : 0
  alarm_name          = "qbank-site-down"
  alarm_description   = "https://${local.domain}/health/ready is not answering. Silenced overnight while the server is stopped on purpose."
  namespace           = "AWS/Route53"
  metric_name         = "HealthCheckStatus"
  dimensions          = { HealthCheckId = aws_route53_health_check.site[0].id }
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
  ok_actions          = [aws_sns_topic.alerts.arn]
}
