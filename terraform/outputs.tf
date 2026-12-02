output "postgres_uri" {
  value     = aiven_pg.banco_caged.service_uri
  sensitive = true
}