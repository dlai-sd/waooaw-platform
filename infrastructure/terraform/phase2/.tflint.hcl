# Implements: work-contracts/WC-220-ai-native-trial.md (the Terraform compile, lint and unit-test gate)
# Constitutional basis: C-041, C-059, C-080
#
# The core ruleset that ships inside tflint: no provider plugin and no network. The recommended preset covers correctness (deprecated syntax,
# duplicate map keys, unpinned module sources, missing version constraints, unused declarations). The documentation and module-layout style rules
# are not enabled: the roots here are deployment roots, not published modules.

config {
  call_module_type = "none"
}

plugin "terraform" {
  enabled = true
  preset  = "recommended"
}

rule "terraform_standard_module_structure" {
  enabled = false
}
