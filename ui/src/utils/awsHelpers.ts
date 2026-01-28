// Mock AWS helper functions for the POC
// In a real implementation, these would interact with AWS SDK

export const getAccountDetails = async (accountId: string) => {
  // This is a mock function - would actually call AWS API
  console.log(`Getting details for account: \${accountId}`);

  // Return mock data
  return {
    id: accountId,
    organization: accountId.includes('DMZ') ? 'DMZ OU' : 'Legacy OU',
    region: 'eu-west-1 (Primary)',
    created: '2021-06-12',
    owner: 'John Smith',
    ownerEmail: 'j.smith@informa.com'
  };
};

export const getAccountCompliance = async (accountId: string) => {
  // Mock function - would call AWS Config API
  console.log(`Getting compliance for account: \${accountId}`);

  // Return mock data
  return {
    criticalIssues: 12,
    highRiskItems: 8,
    mediumRiskItems: 5,
    passedChecks: 24,
    overallRisk: 'HIGH RISK'
  };
};

export const getRemediationItems = async (accountId: string) => {
  // Mock function - would get real findings from Security Hub, Config, etc.
  console.log(`Getting remediation items for account: \${accountId}`);

  // Return mock data
  return [
    {
      title: 'S3 Bucket Public Access',
      description: 'S3 buckets should not be publicly accessible as this poses a security risk.',
      severity: 'CRITICAL',
      type: 'Security',
      resource: 's3://webapp-assets-bucket'
    },
    {
      title: 'EBS Volume Not Encrypted',
      description: 'EBS volumes must be encrypted to meet data protection requirements.',
      severity: 'HIGH',
      type: 'Compliance',
      resource: 'vol-0123456789abcdef0'
    }
  ];
};
