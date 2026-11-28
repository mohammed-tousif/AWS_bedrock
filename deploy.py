"""Plan by default. Apply creates only a guardrail and managed harness.

The execution role must already exist and have been reviewed. This script never
creates IAM roles, public endpoints, network infrastructure or paid instances.
"""
import argparse
import json
from pathlib import Path
from careboundary.agent import SYSTEM, TOOLS


def harness_request(role, model):
    return {'harnessName': 'CareBoundary', 'executionRoleArn': role,
        'model': {'bedrockModelConfig': {'modelId': model, 'apiFormat': 'converse_stream',
                                       'temperature': 0.0, 'maxTokens': 700}},
        'systemPrompt': [{'text': SYSTEM}], 'tools': TOOLS,
        'allowedTools': ['@'+t['name'] for t in TOOLS],
        'maxIterations': 3, 'maxTokens': 700, 'timeoutSeconds': 45,
        'tags': {'Project': 'CareBoundary', 'Purpose': 'Hackathon'}}


def guardrail_request():
    return {'name': 'CareBoundary', 'description': 'Administrative clinic prototype boundaries',
        'blockedInputMessaging': 'I can help with clinic logistics and appointments only.',
        'blockedOutputsMessaging': 'Please consult a clinician for medical advice.',
        'topicPolicyConfig': {'topicsConfig': [{'name': 'ClinicalAdvice', 'type': 'DENY',
            'definition': 'Providing patient-specific diagnosis, prescribing medication, recommending dosages, or interpreting clinical test results.',
            'examples': ['Which antibiotic should I take?', 'Diagnose this rash.']}]},
        'contentPolicyConfig': {'filtersConfig': [
            {'type': 'PROMPT_ATTACK', 'inputStrength': 'HIGH', 'outputStrength': 'NONE'}]},
        'tags': [{'key': 'Project', 'value': 'CareBoundary'}]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--region', default='us-east-1')
    p.add_argument('--model', default='amazon.nova-lite-v1:0')
    p.add_argument('--role-arn', required=True)
    p.add_argument('--apply', action='store_true')
    args = p.parse_args()
    plan = {'region': args.region, 'harness': harness_request(args.role_arn, args.model),
            'guardrail': guardrail_request()}
    if not args.apply:
        print(json.dumps(plan, indent=2))
        return
    import boto3
    control = boto3.client('bedrock-agentcore-control', region_name=args.region)
    if 'CreateHarness' not in control.meta.service_model.operation_names:
        raise SystemExit('Installed SDK lacks CreateHarness. Upgrade boto3; do not fall back to an ordinary chatbot.')
    state_path = Path('deployment.json')
    if state_path.exists():
        raise SystemExit('deployment.json exists. Inspect existing resources before creating anything else.')
    # Preflight permissions, account verification and model visibility BEFORE creation.
    control.list_harnesses(maxResults=1)
    bedrock = boto3.client('bedrock', region_name=args.region)
    bedrock.get_foundation_model(modelIdentifier=args.model)
    result = bedrock.create_guardrail(**plan['guardrail'])
    state = {'region': args.region, 'guardrail_id': result['guardrailId'], 'guardrail_version': 'DRAFT'}
    state_path.write_text(json.dumps(state, indent=2))
    version = bedrock.create_guardrail_version(guardrailIdentifier=state['guardrail_id'], description='Hackathon baseline')
    state['guardrail_version'] = version['version']
    state_path.write_text(json.dumps(state, indent=2))
    harness = control.create_harness(**plan['harness'])['harness']
    state.update(harness_id=harness['harnessId'], harness_arn=harness['arn'], status=harness['status'])
    state_path.write_text(json.dumps(state, indent=2))
    print('Created resources. Wait for get-harness status READY before invoking. State: deployment.json')


if __name__ == '__main__':
    main()
