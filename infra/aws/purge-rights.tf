# --- Deleting an original for good (M13, G-10, ADR-0012) -----------------------------------------------
# The bucket keeps every old version of a file for 30 days (s3.tf). A normal delete only hides the newest
# version, so deleting an original on a coaching's request needs two more rights, on this one role:
#
#   s3:ListBucketVersions  to find the old versions of a file, and
#   s3:DeleteObjectVersion to remove each one.
#
# They are limited to the two folders that hold an uploaded original and its page pictures. Question
# pictures, exports and everything else keep today's rights (they can be hidden, never purged).
#
# This file is separate on purpose: until you apply it, the "Delete original" feature (the feature flag
# `original_deletion`) cannot work and says so in plain words. Apply it with the rest of infra/aws
# (`terraform plan`, read it, `terraform apply`); see docs/operations/original-deletion.md.

data "aws_iam_policy_document" "server_purge" {
  statement {
    sid       = "ListVersionsOfOriginalsAndPages"
    actions   = ["s3:ListBucketVersions"]
    resources = [aws_s3_bucket.files.arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["org/*/ingest/*", "org/*/ingest-pages/*"]
    }
  }
  statement {
    sid     = "DeleteVersionsOfOriginalsAndPages"
    actions = ["s3:DeleteObjectVersion"]
    resources = [
      "${aws_s3_bucket.files.arn}/org/*/ingest/*",
      "${aws_s3_bucket.files.arn}/org/*/ingest-pages/*",
    ]
  }
}

resource "aws_iam_role_policy" "server_purge" {
  name   = "qbank-server-purge-originals"
  role   = aws_iam_role.server.id
  policy = data.aws_iam_policy_document.server_purge.json
}
