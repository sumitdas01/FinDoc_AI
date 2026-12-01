package com.findoc.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.math.BigDecimal;

public class CasePolicyRequest {
    @NotBlank(message = "Case ID is required")
    private String caseId;

    @NotBlank(message = "Tenant ID is required")
    private String tenantId;

    @NotNull(message = "Discrepancy amount cannot be null")
    @DecimalMin(value = "0.0", inclusive = true, message = "Discrepancy must be non-negative")
    private BigDecimal totalDiscrepancyAmount;

    private int findingCount;

    public CasePolicyRequest() {}

    public CasePolicyRequest(String caseId, String tenantId, BigDecimal totalDiscrepancyAmount, int findingCount) {
        this.caseId = caseId;
        this.tenantId = tenantId;
        this.totalDiscrepancyAmount = totalDiscrepancyAmount;
        this.findingCount = findingCount;
    }

    public String getCaseId() { return caseId; }
    public void setCaseId(String caseId) { this.caseId = caseId; }

    public String getTenantId() { return tenantId; }
    public void setTenantId(String tenantId) { this.tenantId = tenantId; }

    public BigDecimal getTotalDiscrepancyAmount() { return totalDiscrepancyAmount; }
    public void setTotalDiscrepancyAmount(BigDecimal totalDiscrepancyAmount) { this.totalDiscrepancyAmount = totalDiscrepancyAmount; }

    public int getFindingCount() { return findingCount; }
    public void setFindingCount(int findingCount) { this.findingCount = findingCount; }
}
