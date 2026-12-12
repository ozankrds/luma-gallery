variable "project_id" { type = string }
variable "state_bucket" { type = string }
variable "aws_account_id" { type = string }
variable "aws_profile" {
  type    = string
  default = null
}
variable "repository" {
  type    = string
  default = "ozankrds/luma-gallery"
}
variable "repository_id" {
  type    = string
  default = "1492777246"
}
variable "repository_owner_id" {
  type    = string
  default = "109107882"
}
