# The one server (ADR-0025): Amazon Linux on ARM, running the same containers as compose.yaml.

data "aws_ssm_parameter" "ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64"
}

resource "aws_eip" "server" {
  domain = "vpc"
  tags   = { Name = "qbank" }
}

locals {
  domain = var.domain_name != "" ? var.domain_name : "${replace(aws_eip.server.public_ip, ".", "-")}.sslip.io"
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/qbank/app"
  retention_in_days = 14
}

resource "aws_instance" "server" {
  ami                    = data.aws_ssm_parameter.ami.value
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.server.id]
  iam_instance_profile   = aws_iam_instance_profile.server.name

  # IMDSv2 only; hop limit 2 so the containers on the server can use the server's role. (The sandbox
  # sits on a network with no route to it.)
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
  }

  root_block_device {
    volume_type = "gp3"
    volume_size = 30
    encrypted   = true
  }

  user_data = templatefile("${path.module}/user-data.sh.tftpl", {
    region        = var.region
    bucket        = aws_s3_bucket.files.bucket
    db_host       = aws_db_instance.main.address
    db_secret     = aws_db_instance.main.master_user_secret[0].secret_arn
    domain        = local.domain
    repo_url      = var.repo_url
    repo_branch   = var.repo_branch
    log_group     = aws_cloudwatch_log_group.app.name
    deploy_script = file("${path.module}/deploy.sh")
  })
  user_data_replace_on_change = false # changing it must never destroy the server; deploy.sh does updates

  tags = { Name = "qbank" }

  lifecycle {
    ignore_changes = [ami, user_data]
  }
}

resource "aws_eip_association" "server" {
  instance_id   = aws_instance.server.id
  allocation_id = aws_eip.server.id
}
