resource "aws_volume_attachment" "restored_attachment" {
  device_name = "/dev/sda1"
  volume_id   = aws_ebs_volume.restored.id
  instance_id = data.aws_instance.existing.id
}
