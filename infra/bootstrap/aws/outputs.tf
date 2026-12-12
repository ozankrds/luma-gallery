output "budget_name" {
  description = "Find this budget in AWS Billing and Cost Management after apply."
  value       = aws_budgets_budget.gallery.name
}
