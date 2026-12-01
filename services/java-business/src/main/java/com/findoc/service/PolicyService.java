package com.findoc.service;

import com.findoc.dto.CasePolicyRequest;
import com.findoc.dto.PolicyEvaluationResult;
import org.springframework.stereotype.Service;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

@Service
public class PolicyService {

    // Thresholds
    private static final BigDecimal AUTO_APPROVE_LIMIT = new BigDecimal("1000.00");
    private static final BigDecimal SENIOR_CONTROLLER_LIMIT = new BigDecimal("10000.00");

    public PolicyEvaluationResult evaluateCase(CasePolicyRequest request) {
        BigDecimal discrepancy = request.getTotalDiscrepancyAmount();
        List<String> notes = new ArrayList<>();

        boolean approvalRequired = true;
        String requiredRole = "FINANCIAL_ANALYST";
        String riskLevel = "LOW";
        BigDecimal exceededBy = BigDecimal.ZERO;

        if (discrepancy.compareTo(AUTO_APPROVE_LIMIT) <= 0 && request.getFindingCount() <= 1) {
            approvalRequired = false;
            riskLevel = "MINIMAL";
            notes.add("Discrepancy within nominal tolerance (<= INR 1,000.00). Eligible for standard resolution.");
        } else if (discrepancy.compareTo(SENIOR_CONTROLLER_LIMIT) > 0) {
            approvalRequired = true;
            requiredRole = "HEAD_OF_FINANCE";
            riskLevel = "CRITICAL";
            exceededBy = discrepancy.subtract(SENIOR_CONTROLLER_LIMIT);
            notes.add("Discrepancy exceeds major threshold (> INR 10,000.00). Requires Head of Finance authorization.");
        } else {
            approvalRequired = true;
            requiredRole = "FINANCIAL_CONTROLLER";
            riskLevel = "ELEVATED";
            notes.add("Discrepancy exceeds analyst autonomy threshold. Controller review mandated.");
        }

        return new PolicyEvaluationResult(
            request.getCaseId(),
            approvalRequired,
            requiredRole,
            riskLevel,
            exceededBy,
            notes
        );
    }
}
