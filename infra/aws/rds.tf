resource "aws_db_subnet_group" "main" {
  name       = "qbank"
  subnet_ids = aws_subnet.private[*].id
}

# PostgreSQL 17, one small instance in one zone (ADR-0025). The admin password is made and kept by
# RDS in Secrets Manager, so it is never in this code, its state or the logs.
resource "aws_db_instance" "main" {
  identifier     = "qbank"
  engine         = "postgres"
  engine_version = "17"
  instance_class = var.db_instance_class

  db_name  = "qbank"
  username = "qbank_owner"

  manage_master_user_password = true

  allocated_storage     = var.db_storage_gb
  max_allocated_storage = var.db_storage_gb * 3
  storage_type          = "gp3"
  storage_encrypted     = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.database.id]
  publicly_accessible    = false
  multi_az               = false # high availability is a later, larger-cost step

  backup_retention_period   = 7 # point-in-time recovery for a week
  backup_window             = "21:00-21:30"
  maintenance_window        = "sun:21:30-sun:22:30"
  copy_tags_to_snapshot     = true
  deletion_protection       = true
  skip_final_snapshot       = false
  final_snapshot_identifier = "qbank-final"

  # The database's own log (errors, slow statements, restarts) goes to CloudWatch, kept 14 days.
  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]
  depends_on                      = [aws_cloudwatch_log_group.database]

  auto_minor_version_upgrade   = true
  performance_insights_enabled = false

  lifecycle {
    ignore_changes = [engine_version] # minor upgrades happen by themselves
  }
}

# Created before the database so the retention applies from the first log line (RDS would otherwise make the
# groups itself, with no expiry).
resource "aws_cloudwatch_log_group" "database" {
  for_each          = toset(["postgresql", "upgrade"])
  name              = "/aws/rds/instance/qbank/${each.key}"
  retention_in_days = 14
}
