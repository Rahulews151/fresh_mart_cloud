/**
 * Fresh Mart Cloud Dashboard JavaScript
 * Handles real-time updates, charts, and interactive features
 */

class FreshMartDashboard {
    constructor() {
        this.charts = {};
        this.updateInterval = 30000; // 30 seconds
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.startRealTimeUpdates();
        this.initializeCharts();
    }

    setupEventListeners() {
        // Sync data button
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="sync"]')) {
                this.syncAllStores();
            }
        });

        // Store selection handlers
        document.addEventListener('change', (e) => {
            if (e.target.matches('.store-selector')) {
                this.updateStoreData(e.target.value);
            }
        });

        // Refresh buttons
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="refresh"]')) {
                this.refreshData();
            }
        });

        // Export functionality
        document.addEventListener('click', (e) => {
            if (e.target.matches('[data-action="export"]')) {
                this.exportData(e.target.dataset.type);
            }
        });
    }

    startRealTimeUpdates() {
        // Initial load
        this.updateRealTimeData();
        
        // Set up periodic updates
        setInterval(() => {
            this.updateRealTimeData();
        }, this.updateInterval);
    }

    async updateRealTimeData() {
        try {
            const response = await fetch('/api/realtime-data');
            const data = await response.json();
            
            this.updateSalesData(data.sales);
            this.updateAlerts(data.alerts);
            this.updateInventoryData(data.inventory_updates);
            
            // Update timestamp
            this.updateLastRefresh();
            
        } catch (error) {
            console.error('Error fetching real-time data:', error);
            this.showError('Failed to update real-time data');
        }
    }

    updateSalesData(salesData) {
        if (!salesData || salesData.length === 0) return;

        const container = document.getElementById('recent-sales');
        if (container) {
            let html = '<h6><i class="fas fa-shopping-cart me-2"></i>Recent Sales</h6>';
            
            salesData.slice(0, 5).forEach(sale => {
                const timeAgo = this.formatTimeAgo(new Date(sale.timestamp));
                html += `
                    <div class="d-flex justify-content-between align-items-center mb-2 p-2 bg-light rounded">
                        <div>
                            <small class="fw-bold">${sale.store_name}</small><br>
                            <small class="text-muted">${timeAgo}</small>
                        </div>
                        <div class="text-end">
                            <span class="badge bg-success">£${sale.amount}</span><br>
                            <small class="text-muted">${sale.items} items</small>
                        </div>
                    </div>
                `;
            });
            
            container.innerHTML = html;
        }
    }

    updateAlerts(alerts) {
        const container = document.getElementById('alerts-container');
        if (!container || !alerts) return;

        let html = '<h6><i class="fas fa-exclamation-triangle me-2"></i>Active Alerts</h6>';
        
        if (alerts.length === 0) {
            html += '<div class="text-muted">No active alerts</div>';
        } else {
            alerts.forEach(alert => {
                const alertClass = this.getAlertClass(alert.type);
                html += `
                    <div class="alert ${alertClass} alert-sm mb-2">
                        <i class="fas fa-${this.getAlertIcon(alert.type)} me-2"></i>
                        <strong>${alert.store_name}:</strong> ${alert.product || alert.message || 'Alert'}
                        ${alert.current_stock ? `(${alert.current_stock} remaining)` : ''}
                    </div>
                `;
            });
        }
        
        container.innerHTML = html;
    }

    updateInventoryData(inventoryUpdates) {
        if (!inventoryUpdates) return;

        // Update inventory badges if present
        const badges = document.querySelectorAll('[data-inventory-update]');
        badges.forEach(badge => {
            const storeId = badge.dataset.storeId;
            const update = inventoryUpdates.find(u => u.store_id == storeId);
            if (update) {
                badge.textContent = update.low_stock_count;
                badge.className = `badge ${update.low_stock_count > 5 ? 'bg-danger' : 'bg-warning'}`;
            }
        });
    }

    async syncAllStores() {
        const button = document.querySelector('[data-action="sync"]');
        if (!button) return;

        const originalText = button.innerHTML;
        button.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Syncing...';
        button.disabled = true;

        try {
            const response = await fetch('/api/sync-data');
            const result = await response.json();
            
            this.showSuccessMessage(`Sync completed! ${result.successful_syncs} stores synced successfully.`);
            
            // Refresh the page after successful sync
            setTimeout(() => {
                window.location.reload();
            }, 2000);
            
        } catch (error) {
            console.error('Sync failed:', error);
            this.showError('Sync failed: ' + error.message);
        } finally {
            button.innerHTML = originalText;
            button.disabled = false;
        }
    }

    async updateStoreData(storeId) {
        if (!storeId) return;

        try {
            const response = await fetch(`/api/store/${storeId}/stats`);
            const stats = await response.json();
            
            this.updateStoreStatsDisplay(stats);
            
        } catch (error) {
            console.error('Error fetching store stats:', error);
        }
    }

    updateStoreStatsDisplay(stats) {
        // Update store-specific displays
        const elements = {
            'store-sales-today': stats.today_sales,
            'store-sales-change': stats.sales_change,
            'store-inventory-value': stats.total_inventory_value,
            'store-low-stock': stats.low_stock_items
        };

        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                if (id === 'store-sales-change') {
                    element.textContent = `${value > 0 ? '+' : ''}${value}%`;
                    element.className = `badge ${value > 0 ? 'bg-success' : value < 0 ? 'bg-danger' : 'bg-secondary'}`;
                } else if (id.includes('sales') || id.includes('value')) {
                    element.textContent = `£${value}`;
                } else {
                    element.textContent = value;
                }
            }
        });
    }

    refreshData() {
        this.updateRealTimeData();
        
        // Refresh charts if they exist
        Object.values(this.charts).forEach(chart => {
            if (chart && typeof chart.update === 'function') {
                chart.update();
            }
        });
    }

    exportData(type) {
        const data = this.getCurrentDashboardData();
        const filename = `fresh_mart_${type}_${new Date().toISOString().split('T')[0]}.json`;
        
        this.downloadJSON(data, filename);
    }

    getCurrentDashboardData() {
        // Collect current dashboard data
        const stats = {};
        
        // Get stat cards data
        document.querySelectorAll('.stat-card h2').forEach((el, index) => {
            const title = el.parentElement.querySelector('h6').textContent;
            stats[title.toLowerCase().replace(/\s+/g, '_')] = el.textContent;
        });

        return {
            timestamp: new Date().toISOString(),
            stats: stats,
            charts: this.getChartsData()
        };
    }

    getChartsData() {
        const chartsData = {};
        
        Object.entries(this.charts).forEach(([name, chart]) => {
            if (chart && chart.data) {
                chartsData[name] = {
                    labels: chart.data.labels,
                    datasets: chart.data.datasets.map(dataset => ({
                        label: dataset.label,
                        data: dataset.data
                    }))
                };
            }
        });
        
        return chartsData;
    }

    downloadJSON(data, filename) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        
        URL.revokeObjectURL(url);
    }

    // Chart management
    initializeCharts() {
        // This will be called by specific chart initialization code
        console.log('Charts initialized');
    }

    registerChart(name, chart) {
        this.charts[name] = chart;
    }

    // Utility functions
    formatTimeAgo(date) {
        const now = new Date();
        const diffMs = now - date;
        const diffMinutes = Math.floor(diffMs / 60000);
        
        if (diffMinutes < 1) return 'Just now';
        if (diffMinutes < 60) return `${diffMinutes}m ago`;
        
        const diffHours = Math.floor(diffMinutes / 60);
        if (diffHours < 24) return `${diffHours}h ago`;
        
        const diffDays = Math.floor(diffHours / 24);
        return `${diffDays}d ago`;
    }

    getAlertClass(type) {
        switch (type) {
            case 'low_stock': return 'alert-warning';
            case 'critical': return 'alert-danger';
            case 'info': return 'alert-info';
            default: return 'alert-secondary';
        }
    }

    getAlertIcon(type) {
        switch (type) {
            case 'low_stock': return 'exclamation-triangle';
            case 'critical': return 'exclamation-circle';
            case 'info': return 'info-circle';
            default: return 'bell';
        }
    }

    updateLastRefresh() {
        const elements = document.querySelectorAll('.last-refresh');
        const now = new Date().toLocaleTimeString();
        
        elements.forEach(el => {
            el.textContent = `Last updated: ${now}`;
        });
    }

    showSuccessMessage(message) {
        this.showToast(message, 'success');
    }

    showError(message) {
        this.showToast(message, 'danger');
    }

    showToast(message, type = 'info') {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        toast.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(toast);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, 5000);
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.dashboard = new FreshMartDashboard();
});

// Export for use in other scripts
window.FreshMartDashboard = FreshMartDashboard;