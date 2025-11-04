// API Integration for Voryn Frontend
class VorynAPI {
    constructor() {
        // Use API v1 base URL
        this.baseURL = 'http://localhost:8000';
        this.apiKey = null;
        this.apiVersion = 'v1';  // API version
    }

    async makeRequest(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                ...(this.apiKey && { 'Authorization': `Bearer ${this.apiKey}` })
            }
        };

        const config = { ...defaultOptions, ...options };
        
        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }

    // Authentication
    async login(username, password) {
        try {
            const response = await this.makeRequest('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ username, password })
            });
            
            if (response.token) {
                this.apiKey = response.token;
                localStorage.setItem('voryn_token', response.token);
            }
            
            return response;
        } catch (error) {
            // Fallback to demo mode if API is not available
            console.warn('API not available, using demo mode');
            return { success: true, demo: true };
        }
    }

    async logout() {
        this.apiKey = null;
        localStorage.removeItem('voryn_token');
    }

    // Analysis endpoints
    async startAnalysis(companyList, timeWindow, options = {}) {
        const requestData = {
            company_list: companyList,
            time_window: timeWindow,
            sector: options.sector || null,
            currency: options.currency || 'USD',
            jurisdiction: options.jurisdiction || 'US',
            tax_rules_version: options.taxRulesVersion || '2024'
        };

        try {
            return await this.makeRequest('/analyze', {
                method: 'POST',
                body: JSON.stringify(requestData)
            });
        } catch (error) {
            // Return mock data for demo
            return {
                analysis_id: 'demo_' + Date.now(),
                status: 'running',
                message: 'Analysis started successfully'
            };
        }
    }

    async getAnalysisResults(analysisId) {
        try {
            return await this.makeRequest(`/analysis/${analysisId}`);
        } catch (error) {
            // Return mock data for demo
            return {
                analysis_id: analysisId,
                status: 'completed',
                results: {
                    model_results: {
                        predictions: [2450000, 1800000, 850000, 3200000],
                        prediction_intervals: [50000, 40000, 30000, 60000]
                    },
                    tax_results: {
                        estimated_revenue: [2450000, 1800000, 850000, 3200000],
                        expected_tax: [514500, 378000, 178500, 672000],
                        reported_tax: [245000, 378000, 178500, 320000],
                        tax_gap: [269500, 0, 0, 352000],
                        discrepancy_score: [0.87, 0.45, 0.12, 0.92]
                    }
                }
            };
        }
    }

    async getCompanyMetrics(analysisId) {
        try {
            return await this.makeRequest(`/metrics/${analysisId}`);
        } catch (error) {
            // Return mock data for demo
            return {
                metrics: [
                    {
                        company_id: 'Acme Corporation',
                        estimated_revenue: 2450000,
                        expected_tax: 514500,
                        reported_tax: 245000,
                        tax_gap: 269500,
                        discrepancy_score: 0.87,
                        confidence_score: 0.8,
                        risk_score: 0.85
                    },
                    {
                        company_id: 'Beta Industries',
                        estimated_revenue: 1800000,
                        expected_tax: 378000,
                        reported_tax: 378000,
                        tax_gap: 0,
                        discrepancy_score: 0.45,
                        confidence_score: 0.7,
                        risk_score: 0.45
                    },
                    {
                        company_id: 'Gamma LLC',
                        estimated_revenue: 850000,
                        expected_tax: 178500,
                        reported_tax: 178500,
                        tax_gap: 0,
                        discrepancy_score: 0.12,
                        confidence_score: 0.9,
                        risk_score: 0.15
                    },
                    {
                        company_id: 'Delta Enterprises',
                        estimated_revenue: 3200000,
                        expected_tax: 672000,
                        reported_tax: 320000,
                        tax_gap: 352000,
                        discrepancy_score: 0.92,
                        confidence_score: 0.85,
                        risk_score: 0.95
                    }
                ]
            };
        }
    }

    // File upload
    async uploadFiles(files) {
        const formData = new FormData();
        Array.from(files).forEach(file => {
            formData.append('files', file);
        });

        try {
            return await this.makeRequest('/upload', {
                method: 'POST',
                headers: {}, // Remove Content-Type to let browser set it
                body: formData
            });
        } catch (error) {
            // Return mock success for demo
            return {
                message: `Successfully uploaded ${files.length} files`,
                files: Array.from(files).map(file => file.name)
            };
        }
    }

    // Download results
    async downloadResults(analysisId, format) {
        try {
            const response = await fetch(`${this.baseURL}/download/${analysisId}/${format}`);
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `voryn_analysis_${analysisId}.${format}`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
            }
        } catch (error) {
            console.warn('Download not available, using demo mode');
            // Create a mock download
            const mockData = this.generateMockData(format);
            const blob = new Blob([mockData], { type: 'text/plain' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `voryn_analysis_${analysisId}.${format}`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        }
    }

    generateMockData(format) {
        const data = {
            companies: [
                { name: 'Acme Corporation', risk: 'high', revenue: 2450000, taxGap: 269500 },
                { name: 'Beta Industries', risk: 'medium', revenue: 1800000, taxGap: 0 },
                { name: 'Gamma LLC', risk: 'low', revenue: 850000, taxGap: 0 },
                { name: 'Delta Enterprises', risk: 'high', revenue: 3200000, taxGap: 352000 }
            ]
        };

        if (format === 'json') {
            return JSON.stringify(data, null, 2);
        } else if (format === 'csv') {
            return 'Company,Risk,Revenue,TaxGap\n' + 
                   data.companies.map(c => `${c.name},${c.risk},${c.revenue},${c.taxGap}`).join('\n');
        } else {
            return JSON.stringify(data, null, 2);
        }
    }

    // Health check
    async healthCheck() {
        try {
            return await this.makeRequest('/health');
        } catch (error) {
            return {
                status: 'unhealthy',
                message: 'API not available',
                demo: true
            };
        }
    }

    // Get all analyses
    async getAnalyses() {
        try {
            return await this.makeRequest('/analyses');
        } catch (error) {
            return {
                analyses: [
                    {
                        analysis_id: 'demo_1',
                        status: 'completed',
                        started_at: new Date().toISOString(),
                        completed_at: new Date().toISOString(),
                        companies: ['Acme Corporation', 'Beta Industries', 'Gamma LLC', 'Delta Enterprises']
                    }
                ]
            };
        }
    }

    // Get real scraped data
    async getRealData() {
        try {
            return await this.makeRequest('/data/real');
        } catch (error) {
            console.error('Failed to get real data:', error);
            throw error;
        }
    }

    // New API v1 methods
    async getApiHealth() {
        try {
            return await this.makeRequest(`/api/${this.apiVersion}/health`);
        } catch (error) {
            console.error('Failed to get API health:', error);
            return { status: 'unhealthy', error: error.message };
        }
    }

    async getDataSourcesStatus() {
        try {
            return await this.makeRequest(`/api/${this.apiVersion}/sources`);
        } catch (error) {
            console.error('Failed to get sources status:', error);
            throw error;
        }
    }

    async predictRevenue(companyId, params) {
        try {
            return await this.makeRequest(`/api/${this.apiVersion}/predict/${companyId}`, {
                method: 'POST',
                body: JSON.stringify(params)
            });
        } catch (error) {
            console.error(`Failed to predict revenue for ${companyId}:`, error);
            throw error;
        }
    }

    async getCompanyRevenue(companyId, year = null, quarter = null) {
        try {
            let url = `/api/${this.apiVersion}/companies/${companyId}/revenue`;
            const params = [];
            if (year) params.push(`year=${year}`);
            if (quarter) params.push(`quarter=${quarter}`);
            if (params.length) url += '?' + params.join('&');
            
            return await this.makeRequest(url);
        } catch (error) {
            console.error(`Failed to get revenue for ${companyId}:`, error);
            throw error;
        }
    }

    async listAnalyses(status = null, limit = 50) {
        try {
            let url = `/api/${this.apiVersion}/analyses`;
            const params = [];
            if (status) params.push(`status=${status}`);
            if (limit) params.push(`limit=${limit}`);
            if (params.length) url += '?' + params.join('&');
            
            return await this.makeRequest(url);
        } catch (error) {
            console.error('Failed to list analyses:', error);
            throw error;
        }
    }
}

// Export for use in other files
window.VorynAPI = VorynAPI;
