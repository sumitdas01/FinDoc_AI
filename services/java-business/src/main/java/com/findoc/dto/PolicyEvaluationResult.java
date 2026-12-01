package com.findoc.dto;

import java.math.BigDecimal;
import java.util.List;

public class PolicyEvaluationResult {
    private String caseId;
    private boolean approvalRequired;
    private String requiredRole;
    private String riskLevel;
    private BigDecimal thresholdExceededBy;
    private List<String> complianceNotes;

    public PolicyEvaluationResult() {}

    public PolicyEvaluationResult(String caseId, boolean approvalRequired, String requiredRole,
                                  String riskLevel, BigDecimal thresholdExceededBy, List<String> complianceNotes) {
        this.caseId = caseId;
        this.approvalRequired = approvalRequired;
        this.requiredRole = requiredRole;
        this.riskLevel = riskLevel;
        this.thresholdExceededBy = thresholdExceededBy;
        this.complianceNotes = complianceNotes;
    }

    public String getCaseId() { return caseId; }
    public boolean isApprovalRequired() { return approvalRequired; }
    public String getRequiredRole() { return requiredRole; }
    public String getRiskLevel() { return riskLevel; }
    public BigDecimal getThresholdExceededBy() { return thresholdExceededBy; }
    public List<String> getComplianceNotes() { return complianceNotes; }
}
