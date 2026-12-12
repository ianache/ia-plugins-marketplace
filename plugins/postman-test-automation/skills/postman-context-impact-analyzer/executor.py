import os
from datetime import datetime


def execute_tc_analysis(run_id, microservice, environment, workspace='.'):
    # Route to correct location per pathmap.json: .iap_kbm/postman-test-automation/runs/<run-id>/tasks/T01/
    output_dir = os.path.join(workspace, '.iap_kbm', 'postman-test-automation', 'runs', run_id, 'tasks', 'T01')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"automation-context.yaml")
    fm = f"""---
type: TC-ANALYSIS
title: "Test Case Analysis - {microservice}"
status: draft
metadata:
  run_id: {run_id}
  microservice: {microservice}
  created_at: {datetime.utcnow().isoformat()}Z
  skill: postman-context-impact-analyzer
  version: 0.1.0
---
# Test Case Context Impact Analysis

## Overview
Analysis of test case scope, dependencies, and impact for {microservice} automation.

## Service Context
- **Microservice**: {microservice}
- **Environment**: {environment.get('base_url', 'undefined')}
- **Analysis Date**: {datetime.utcnow().isoformat()}Z

## Test Scope
- Core functionality endpoints
- Error handling scenarios
- Integration points with dependent services
- Authentication and authorization flows

## Dependencies Identified
- API Gateway for request routing
- Authentication service for credential validation
- Database for state management
- External payment processor integration

## Impact Assessment
- Scope: Comprehensive API testing
- Risk Level: Medium
- Coverage Target: 85%+
"""
    with open(path, "w") as f:
        f.write(fm)
    return path
