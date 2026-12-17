$ErrorActionPreference = 'Stop'
$previousScope = $env:KG_SCOPE
function Run-Python {
    $pythonArguments = $args
    & python @pythonArguments
    if ($LASTEXITCODE -ne 0) { throw "Python verification failed: $($pythonArguments -join ' ')" }
}
Push-Location $PSScriptRoot
try {
    Run-Python @('open_data.py')
    Run-Python @('create_acceptance_set.py')
    foreach ($scope in @('HOUSE-A','HOUSE-B','all')) {
        $env:KG_SCOPE = $scope
        Run-Python @('export_graph.py')
    }
    Run-Python @('build_alignment.py')
    Run-Python @('validate_alignment.py')
    Run-Python @('validate_middle.py')
    Run-Python @('validate.py')
    Run-Python @('validate_navigation.py')
    Run-Python @('validate_enrichment.py')
    Run-Python @('validate_house_b.py')
    Run-Python @('validate_scoped_inference.py')
    Run-Python @('identity_review.py','export')
    Run-Python @('kg_store.py','build')
    Run-Python @('retrieval.py')
    Run-Python @('validate_services.py')
    Run-Python @('validate_nl_query.py')
    Run-Python @('validate_nl_query_stages.py')
    Run-Python @('validate_nl_query_stage3.py')
    Run-Python @('validate_release.py')
    Run-Python @('evaluate_holdout.py')
    Run-Python @('validate_http.py')
    Run-Python @('validate_rag.py')
    Run-Python @('validate_question_target.py')
    Run-Python @('validate_reception_import.py')
    Run-Python @('validate_remaining_import.py')
    Run-Python @('validate_evidence_trace.py')
    Run-Python @('validate_relative_objects.py')
    Run-Python @('validate_query_understanding.py')
    Run-Python @('validate_counter_constraint.py')
    Run-Python @('validate_dialogue_refinement.py')
    Run-Python @('validate_generic_tasks.py')
    Run-Python @('validate_related_evidence.py')
    Run-Python @('validate_service_recovery.py')
    Run-Python @('validate_react.py')
} finally {
    $env:KG_SCOPE = $previousScope
    Pop-Location
}
