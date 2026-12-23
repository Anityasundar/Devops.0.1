
resource "aws_ebs_volume" "restored" {
  availability_zone = data.aws_instance.existing.availability_zone
  snapshot_id       = "snap-0f5391675a48dbf3f"
  type              = "gp3"

  tags = {
    Name = "DevOps-Restored-Volume"
  }
}

