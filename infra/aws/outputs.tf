output "site_address" {
  description = "Open this once the first deploy has finished (a few minutes after apply)."
  value       = "https://${local.domain}"
}

output "server_public_ip" {
  description = "If you use your own domain, point its A record here."
  value       = aws_eip.server.public_ip
}

output "server_instance_id" {
  description = "For Session Manager: aws ssm start-session --target <this>"
  value       = aws_instance.server.id
}

output "files_bucket" {
  value = aws_s3_bucket.files.bucket
}

output "database_address" {
  value = aws_db_instance.main.address
}

output "dashboard_url" {
  value = "https://${var.region}.console.aws.amazon.com/cloudwatch/home?region=${var.region}#dashboards:name=qbank"
}
