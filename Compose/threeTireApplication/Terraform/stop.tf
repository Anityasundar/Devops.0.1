
resource "aws_ec2_instance_state" "existing" {
  instance_id = data.aws_instance.existing.id
  state       = "stopped"
}

