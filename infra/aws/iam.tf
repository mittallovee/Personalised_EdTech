# --- The server's role: what the containers on it may do -----------------------------------------

data "aws_iam_policy_document" "ec2_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "server" {
  name               = "qbank-server"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume.json
}

# Session Manager: a browser shell on the server with no open port and no SSH key.
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.server.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

data "aws_iam_policy_document" "server" {
  statement {
    sid       = "FilesBucketObjects"
    actions   = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"]
    resources = ["${aws_s3_bucket.files.arn}/*"]
  }
  statement {
    sid       = "FilesBucketList"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.files.arn]
  }
  statement {
    sid       = "OwnParameters"
    actions   = ["ssm:GetParameter", "ssm:GetParameters", "ssm:GetParametersByPath", "ssm:PutParameter"]
    resources = ["arn:aws:ssm:${var.region}:${data.aws_caller_identity.me.account_id}:parameter/qbank/*"]
  }
  statement {
    sid       = "DatabaseAdminPassword"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_db_instance.main.master_user_secret[0].secret_arn]
  }
  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.app.arn}:*"]
  }
}

resource "aws_iam_role_policy" "server" {
  name   = "qbank-server"
  role   = aws_iam_role.server.id
  policy = data.aws_iam_policy_document.server.json
}

resource "aws_iam_instance_profile" "server" {
  name = "qbank-server"
  role = aws_iam_role.server.name
}

# --- The document sandbox's own identity ----------------------------------------------------------
# The sandbox has no route to the instance's metadata service, so it cannot use the server's role. It
# gets its own user whose only power is to read originals and write page pictures. Its access key is
# made by infra/aws/create-ingest-key.sh (so the secret is never in Terraform state).

resource "aws_iam_user" "ingest" {
  name = "qbank-ingest-sandbox"
}

data "aws_iam_policy_document" "ingest" {
  statement {
    sid       = "ReadOriginals"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.files.arn}/org/*/ingest/*"]
  }
  statement {
    sid       = "WritePagePictures"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.files.arn}/org/*/ingest-pages/*"]
  }
}

resource "aws_iam_user_policy" "ingest" {
  name   = "qbank-ingest-sandbox"
  user   = aws_iam_user.ingest.name
  policy = data.aws_iam_policy_document.ingest.json
}
