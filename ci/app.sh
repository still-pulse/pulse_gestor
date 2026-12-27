# shellcheck shell=bash disable=SC2034
# What is specific to pulse_gestor in the CI. Read by ci/ci.sh; do not run it directly.
APP="pulse_gestor"
FRAPPE_REF="version-15"

# Apps installed on the bench before this one, in order: name, repository, ref ("private": downloaded beforehand).
# clm is in required_apps, and busca_cnpj is in clm's required_apps.
BENCH_APPS=(
	"erpnext frappe/erpnext version-15"
	"busca_cnpj miranda-ale/busca_cnpj develop"
	"clm still-pulse/clm develop private"
)

server_site() {
	step "Install the apps"
	bench --site "$SITE" install-app erpnext busca_cnpj clm pulse_gestor
	step "Build the assets"
	bench build
	step "Prepare the test data"
	bench --site "$SITE" set-config allow_tests true
	# ERPNext's before_tests (test setup wizard) does not run with --app of another app.
	bench --site "$SITE" execute erpnext.setup.utils.before_tests
}
