# K-13 alarms, checked offline: `terraform test` with mock providers (fake AWS: nothing is created and
# no credentials are needed). Each run applies the whole configuration against the mocks and checks
# what would be built. Run from infra/aws: terraform init -backend=false && terraform test

mock_provider "aws" {
  mock_data "aws_ssm_parameter" {
    defaults = { value = "ami-12345678" }
  }
  mock_data "aws_availability_zones" {
    defaults = { names = ["zone-a", "zone-b"] }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
  # The provider checks that these look like real ARNs (AWS resource names).
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:us-east-1:111122223333:qbank-alerts" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::111122223333:role/qbank-mock" }
  }
  mock_resource "aws_route53_health_check" {
    defaults = { arn = "arn:aws:route53:::healthcheck/mock" }
  }
  mock_resource "aws_db_instance" {
    defaults = {
      arn                = "arn:aws:rds:us-east-1:111122223333:db:qbank"
      master_user_secret = [{ secret_arn = "arn:aws:secretsmanager:us-east-1:111122223333:secret:rds-mock", kms_key_id = "", secret_status = "active" }]
    }
  }
}

mock_provider "aws" {
  alias = "us_east_1"
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:us-east-1:111122223333:qbank-alerts-us-east-1" }
  }
}

variables {
  alert_email = "alerts@example.test"
}

run "default_region_reuses_the_main_topic_and_pauses_at_night" {
  command = apply

  assert {
    condition     = length(aws_sns_topic.alerts_us_east_1) == 0
    error_message = "In us-east-1 the uptime alarm must use the main topic, not a second one."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.site_down[0].alarm_actions == toset([aws_sns_topic.alerts.arn])
    error_message = "The uptime alarm must email through the main topic."
  }
  assert {
    condition     = aws_route53_health_check.site[0].resource_path == "/health/ready" && aws_route53_health_check.site[0].type == "HTTPS"
    error_message = "The uptime check must call /health/ready over HTTPS."
  }
  assert {
    condition = (
      jsondecode(aws_scheduler_schedule.uptime["pause-uptime"].target[0].input).Disabled == true &&
      jsondecode(aws_scheduler_schedule.uptime["resume-uptime"].target[0].input).Disabled == false
    )
    error_message = "The night stop must switch the uptime check off and then on again."
  }
  assert {
    condition     = toset(keys(aws_cloudwatch_metric_alarm.app)) == toset(["api-server-errors", "api-slow", "background-failures"])
    error_message = "The three log-based alarms must exist."
  }
  assert {
    condition     = length(jsondecode(aws_cloudwatch_dashboard.main.dashboard_body).widgets) == 6
    error_message = "The dashboard must show the uptime widget and the five others."
  }
}

run "another_region_gets_its_own_topic_in_us_east_1" {
  command = apply
  variables {
    region = "ap-south-1"
  }

  assert {
    condition     = length(aws_sns_topic.alerts_us_east_1) == 1 && length(aws_sns_topic_subscription.email_us_east_1) == 1
    error_message = "Outside us-east-1 the uptime alarm needs a topic (and email subscription) in us-east-1."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.site_down[0].alarm_actions == toset([aws_sns_topic.alerts_us_east_1[0].arn])
    error_message = "The uptime alarm must email through the us-east-1 topic."
  }
}

run "uptime_check_off_builds_everything_else" {
  command = apply
  variables {
    uptime_check_enabled = false
  }

  assert {
    condition     = length(aws_route53_health_check.site) == 0 && length(aws_cloudwatch_metric_alarm.site_down) == 0 && length(aws_scheduler_schedule.uptime) == 0
    error_message = "With the uptime check off there is no check, alarm or switch schedule."
  }
  assert {
    condition     = length(jsondecode(aws_cloudwatch_dashboard.main.dashboard_body).widgets) == 5
    error_message = "The dashboard must still show the five other widgets."
  }
}

run "no_night_stop_means_no_pause" {
  command = apply
  variables {
    schedule_enabled = false
  }

  assert {
    condition     = length(aws_route53_health_check.site) == 1 && length(aws_scheduler_schedule.uptime) == 0 && length(aws_iam_role_policy.scheduler_uptime) == 0
    error_message = "Without the night stop the check stays on all day and nothing switches it."
  }
}
