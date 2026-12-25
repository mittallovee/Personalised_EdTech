# K-13 alerts, checked offline: `terraform test` with a mock provider (a fake AWS: nothing is created and no
# credentials are needed). Each run applies the whole configuration against the mock and checks what would be
# built, so a plan-time error or a lost alarm is caught in CI, not in CloudShell.
# Run from infra/aws: terraform init -backend=false && terraform test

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
  mock_resource "aws_ssm_document" {
    defaults = { latest_version = "1" }
  }
  # The provider checks that these look like real ARNs (AWS resource names).
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:us-east-1:111122223333:qbank-alerts" }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::111122223333:role/qbank-mock" }
  }
  mock_resource "aws_db_instance" {
    defaults = {
      arn                = "arn:aws:rds:us-east-1:111122223333:db:qbank"
      master_user_secret = [{ secret_arn = "arn:aws:secretsmanager:us-east-1:111122223333:secret:rds-mock", kms_key_id = "", secret_status = "active" }]
    }
  }
}

variables {
  alert_email = "alerts@example.test"
}

run "every_alarm_exists_and_a_timed_night_stop_silences_the_uptime_alarm" {
  command = apply
  variables {
    schedule_enabled = true
  }

  assert {
    condition     = aws_route53_health_check.site[0].resource_path == "/health/ready" && aws_route53_health_check.site[0].type == "HTTPS"
    error_message = "The uptime check must call /health/ready over HTTPS."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.site_down[0].alarm_actions == toset([aws_sns_topic.alerts.arn])
    error_message = "The uptime alarm must email the alert topic."
  }
  assert {
    condition     = alltrue([for name in ["alarms-off", "alarms-on", "alarms-reset"] : contains(keys(aws_scheduler_schedule.night), name)])
    error_message = "The uptime alarm must be silenced before the night stop, switched on and reset in the morning."
  }
  assert {
    condition = alltrue([
      for alarm in [aws_cloudwatch_metric_alarm.app_errors, aws_cloudwatch_metric_alarm.http_5xx, aws_cloudwatch_metric_alarm.slow_requests, aws_cloudwatch_metric_alarm.jobs_failed] :
      alarm.alarm_actions == toset([aws_sns_topic.alerts.arn])
    ])
    error_message = "Every application alarm must email the alert topic."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.jobs_failed.threshold == 1 && aws_cloudwatch_metric_alarm.slow_requests.threshold == 20
    error_message = "One failed job is enough for an email; slow requests alarm at 20 in 15 minutes."
  }
  assert {
    condition = alltrue([
      for metric in ["AppErrors", "Http5xx", "SlowRequests", "JobsFailed"] : strcontains(aws_cloudwatch_dashboard.main.dashboard_body, "\"${metric}\"")
    ])
    error_message = "The dashboard must show every application metric."
  }
}

run "another_region_builds_everything_but_the_uptime_check" {
  command = apply
  variables {
    region = "ap-south-1"
  }

  assert {
    condition     = length(aws_route53_health_check.site) == 0 && length(aws_cloudwatch_metric_alarm.site_down) == 0
    error_message = "Route 53 reports its metric only in us-east-1: no uptime check elsewhere."
  }
  assert {
    condition     = !contains(keys(aws_scheduler_schedule.night), "alarms-off")
    error_message = "Without an uptime alarm there is nothing to silence at night."
  }
  assert {
    condition     = aws_cloudwatch_metric_alarm.jobs_failed.alarm_name == "qbank-jobs-failed"
    error_message = "The application alarms do not depend on the region."
  }
}

run "by_default_nothing_is_stopped_on_a_timer" {
  command = apply

  assert {
    condition     = length(aws_scheduler_schedule.night) == 0
    error_message = "Without the night stop nothing is stopped or silenced."
  }
  assert {
    condition     = length(aws_cloudwatch_metric_alarm.site_down) == 1
    error_message = "The uptime alarm still runs all day."
  }
}

# M14 14k: the nightly update installs only when the owner opts in.
run "owner_features_start_off" {
  command = apply

  assert {
    condition = (
      length(aws_ssm_document.auto_update) == 0 &&
      length(aws_ssm_association.auto_update) == 0 &&
      length(aws_ssm_parameter.auto_update) == 0
    )
    error_message = "No installer until the owner opts in."
  }
}

run "nightly_main" {
  command = apply
  variables {
    auto_update_enabled = true
    schedule_enabled    = false
    repo_branch         = "main"
  }

  assert {
    condition = alltrue([
      for line in [
        "OnCalendar=*-*-* 22:00:00 UTC", "Persistent=true", "RandomizedDelaySec=300",
        "ExecStart=/opt/qbank/deploy.sh --nightly", "systemctl enable qbank-update.timer",
        "systemctl restart qbank-update.timer", "QBANK_NIGHTLY_DEPLOY_FAILED"
      ] : strcontains(jsondecode(aws_ssm_document.auto_update[0].content).mainSteps[0].inputs.runCommand[0], line)
    ])
    error_message = "The installed timer must deploy nightly with jitter and report failures."
  }
  assert {
    condition = alltrue([
      for line in ["flock -n 9", "REPO_BRANCH=refs/heads/main", "param auto_update_utc", "now >= start + 600"] :
      strcontains(file("${path.module}/deploy.sh"), line)
    ])
    error_message = "Manual and nightly deploys must share a lock and nightly starts must be guarded."
  }
}

run "refuse_the_night_stop" {
  command = plan
  variables {
    schedule_enabled    = true
    auto_update_enabled = true
    repo_branch         = "main"
  }
  expect_failures = [aws_ssm_parameter.auto_update]
}

run "refuse_a_daytime_timer" {
  command = plan
  variables {
    auto_update_utc = "08:00"
  }
  expect_failures = [var.auto_update_utc]
}
