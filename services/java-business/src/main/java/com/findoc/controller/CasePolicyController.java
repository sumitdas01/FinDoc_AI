package com.findoc.controller;

import com.findoc.dto.CasePolicyRequest;
import com.findoc.dto.PolicyEvaluationResult;
import com.findoc.service.PolicyService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/business")
@CrossOrigin(origins = "*")
public class CasePolicyController {

    private final PolicyService policyService;

    public CasePolicyController(PolicyService policyService) {
        this.policyService = policyService;
    }

    @PostMapping("/policy/evaluate")
    public ResponseEntity<PolicyEvaluationResult> evaluatePolicy(
            @RequestHeader(value = "X-Correlation-ID", required = false) String correlationId,
            @Valid @RequestBody CasePolicyRequest request) {
        
        PolicyEvaluationResult result = policyService.evaluateCase(request);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> health() {
        Map<String, Object> resp = new HashMap<>();
        resp.put("status", "UP");
        resp.put("service", "FinDoc Java Business Service");
        resp.put("version", "1.0.0");
        resp.put("runtime", "OpenJDK 21");
        return ResponseEntity.ok(resp);
    }
}
