// HTMX Integration and Extensions
class HTMXIntegration {
    constructor() {
        this.init();
    }

    init() {
        this.setupHTMXConfig();
        this.setupGlobalEventListeners();
        this.setupCustomExtensions();
        this.setupProgressIndicators();
    }

    setupHTMXConfig() {
        if (typeof htmx === 'undefined') {
            console.warn('HTMX not loaded');
            return;
        }

        // Configure HTMX
        htmx.config.globalViewTransitions = true;
        htmx.config.useTemplateFragments = true;
        htmx.config.defaultSwapStyle = 'outerHTML';
        htmx.config.defaultSwapDelay = 0;
        htmx.config.defaultSettleDelay = 20;
        htmx.config.includeIndicatorStyles = false; // We use custom indicators
        htmx.config.requestClass = 'htmx-request';
        htmx.config.addedClass = 'htmx-added';
        htmx.config.settlingClass = 'htmx-settling';
        htmx.config.swappingClass = 'htmx-swapping';
    }

    setupGlobalEventListeners() {
        // Before request
        document.body.addEventListener('htmx:beforeRequest', (e) => {
            this.handleBeforeRequest(e);
        });

        // After request
        document.body.addEventListener('htmx:afterRequest', (e) => {
            this.handleAfterRequest(e);
        });

        // Before swap
        document.body.addEventListener('htmx:beforeSwap', (e) => {
            this.handleBeforeSwap(e);
        });

        // After swap
        document.body.addEventListener('htmx:afterSwap', (e) => {
            this.handleAfterSwap(e);
        });

        // After settle
        document.body.addEventListener('htmx:afterSettle', (e) => {
            this.handleAfterSettle(e);
        });

        // Error handling
        document.body.addEventListener('htmx:responseError', (e) => {
            this.handleResponseError(e);
        });

        document.body.addEventListener('htmx:sendError', (e) => {
            this.handleSendError(e);
        });

        // Timeout handling
        document.body.addEventListener('htmx:timeout', (e) => {
            this.handleTimeout(e);
        });

        // Validation
        document.body.addEventListener('htmx:validation:validate', (e) => {
            this.handleValidation(e);
        });
    }

    setupCustomExtensions() {
        // Custom HTMX extension for strategy management
        htmx.defineExtension('strategy-manager', {
            onEvent: (name, evt) => {
                if (name === 'htmx:afterSwap') {
                    this.reinitializeStrategyComponents(evt.target);
                }
            }
        });

        // Custom extension for real-time updates
        htmx.defineExtension('realtime-updates', {
            onEvent: (name, evt) => {
                if (name === 'htmx:afterSwap') {
                    this.setupRealtimeUpdates(evt.target);
                }
            }
        });

        // Custom extension for form validation
        htmx.defineExtension('form-validation', {
            onEvent: (name, evt) => {
                if (name === 'htmx:beforeRequest' && evt.detail.elt.tagName === 'FORM') {
                    return this.validateForm(evt.detail.elt);
                }
            }
        });
    }

    setupProgressIndicators() {
        // Create global progress bar
        const progressBar = document.createElement('div');
        progressBar.id = 'htmx-progress-bar';
        progressBar.className = 'htmx-progress-bar';
        progressBar.innerHTML = '<div class="htmx-progress-fill"></div>';
        document.body.appendChild(progressBar);

        // Style the progress bar
        const style = document.createElement('style');
        style.textContent = `
            .htmx-progress-bar {
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 3px;
                background: rgba(0, 0, 0, 0.1);
                z-index: 9999;
                opacity: 0;
                transition: opacity 0.2s ease;
            }
            
            .htmx-progress-bar.active {
                opacity: 1;
            }
            
            .htmx-progress-fill {
                height: 100%;
                background: linear-gradient(90deg, #00d4aa, #10b981);
                width: 0%;
                transition: width 0.3s ease;
            }
        `;
        document.head.appendChild(style);
    }

    handleBeforeRequest(e) {
        const element = e.detail.elt;
        
        // Show loading indicator
        this.showLoadingIndicator(element);
        
        // Show progress bar
        this.showProgressBar();
        
        // Disable form elements to prevent double submission
        if (element.tagName === 'FORM') {
            this.disableFormElements(element);
        }
        
        // Add request class for styling
        element.classList.add('htmx-loading');
    }

    handleAfterRequest(e) {
        const element = e.detail.elt;
        const xhr = e.detail.xhr;
        
        // Hide loading indicator
        this.hideLoadingIndicator(element);
        
        // Hide progress bar
        this.hideProgressBar();
        
        // Re-enable form elements
        if (element.tagName === 'FORM') {
            this.enableFormElements(element);
        }
        
        // Remove request class
        element.classList.remove('htmx-loading');
        
        // Handle response status
        if (xhr.status >= 400) {
            this.handleErrorResponse(xhr, element);
        } else if (xhr.status >= 200 && xhr.status < 300) {
            this.handleSuccessResponse(xhr, element);
        }
    }

    handleBeforeSwap(e) {
        const element = e.detail.elt;
        const response = e.detail.xhr.response;
        
        // Check if response contains error
        if (response.includes('error-message')) {
            // Don't swap, just show error
            e.preventDefault();
            this.showErrorFromResponse(response);
        }
    }

    handleAfterSwap(e) {
        const element = e.target;
        
        // Reinitialize components in swapped content
        this.reinitializeComponents(element);
        
        // Setup new event listeners
        this.setupEventListenersInElement(element);
        
        // Initialize charts if any
        this.initializeChartsInElement(element);
        
        // Setup form validation
        this.setupFormValidationInElement(element);
    }

    handleAfterSettle(e) {
        const element = e.target;
        
        // Trigger custom settled event
        element.dispatchEvent(new CustomEvent('htmx:settled', {
            detail: { element }
        }));
    }

    handleResponseError(e) {
        const xhr = e.detail.xhr;
        const element = e.detail.elt;
        
        let message = 'Wystąpił błąd podczas przetwarzania żądania';
        
        try {
            const response = JSON.parse(xhr.response);
            message = response.message || message;
        } catch (err) {
            // Response is not JSON
        }
        
        this.showErrorMessage(message, element);
    }

    handleSendError(e) {
        this.showErrorMessage('Błąd połączenia z serwerem', e.detail.elt);
    }

    handleTimeout(e) {
        this.showErrorMessage('Żądanie przekroczyło limit czasu', e.detail.elt);
    }

    handleValidation(e) {
        const element = e.detail.elt;
        const isValid = this.validateElement(element);
        
        if (!isValid) {
            e.preventDefault();
        }
    }

    showLoadingIndicator(element) {
        // Add loading spinner to element
        const indicator = element.querySelector('.loading-indicator');
        if (indicator) {
            indicator.classList.remove('hidden');
        } else {
            // Create temporary indicator
            const spinner = document.createElement('div');
            spinner.className = 'htmx-loading-spinner';
            spinner.innerHTML = '<div class="spinner"></div>';
            element.appendChild(spinner);
        }
    }

    hideLoadingIndicator(element) {
        const indicator = element.querySelector('.loading-indicator');
        if (indicator) {
            indicator.classList.add('hidden');
        }
        
        const spinner = element.querySelector('.htmx-loading-spinner');
        if (spinner) {
            spinner.remove();
        }
    }

    showProgressBar() {
        const progressBar = document.getElementById('htmx-progress-bar');
        if (progressBar) {
            progressBar.classList.add('active');
            const fill = progressBar.querySelector('.htmx-progress-fill');
            if (fill) {
                fill.style.width = '30%';
                
                // Animate to 90% over 2 seconds
                setTimeout(() => {
                    fill.style.width = '90%';
                }, 100);
            }
        }
    }

    hideProgressBar() {
        const progressBar = document.getElementById('htmx-progress-bar');
        if (progressBar) {
            const fill = progressBar.querySelector('.htmx-progress-fill');
            if (fill) {
                fill.style.width = '100%';
                
                setTimeout(() => {
                    progressBar.classList.remove('active');
                    fill.style.width = '0%';
                }, 200);
            }
        }
    }

    disableFormElements(form) {
        const elements = form.querySelectorAll('input, button, select, textarea');
        elements.forEach(el => {
            el.disabled = true;
            el.dataset.wasDisabled = el.disabled;
        });
    }

    enableFormElements(form) {
        const elements = form.querySelectorAll('input, button, select, textarea');
        elements.forEach(el => {
            if (el.dataset.wasDisabled !== 'true') {
                el.disabled = false;
            }
            delete el.dataset.wasDisabled;
        });
    }

    handleErrorResponse(xhr, element) {
        let message = 'Wystąpił błąd';
        
        try {
            const response = JSON.parse(xhr.response);
            message = response.message || response.error || message;
        } catch (err) {
            if (xhr.status === 404) {
                message = 'Nie znaleziono zasobu';
            } else if (xhr.status === 403) {
                message = 'Brak uprawnień';
            } else if (xhr.status === 500) {
                message = 'Błąd serwera';
            }
        }
        
        this.showErrorMessage(message, element);
    }

    handleSuccessResponse(xhr, element) {
        // Check for success message in response
        try {
            const response = JSON.parse(xhr.response);
            if (response.message) {
                this.showSuccessMessage(response.message, element);
            }
        } catch (err) {
            // Response is not JSON, check for data attributes
            const successMessage = element.dataset.successMessage;
            if (successMessage) {
                this.showSuccessMessage(successMessage, element);
            }
        }
    }

    showErrorMessage(message, element) {
        if (window.showToast) {
            window.showToast(message, 'error');
        } else {
            console.error(message);
        }
    }

    showSuccessMessage(message, element) {
        if (window.showToast) {
            window.showToast(message, 'success');
        } else {
            console.log(message);
        }
    }

    showErrorFromResponse(response) {
        const parser = new DOMParser();
        const doc = parser.parseFromString(response, 'text/html');
        const errorElement = doc.querySelector('.error-message');
        
        if (errorElement) {
            this.showErrorMessage(errorElement.textContent);
        }
    }

    reinitializeComponents(element) {
        // Reinitialize dropdowns
        if (window.app && window.app.components && window.app.components.dropdown) {
            window.app.components.dropdown.initializeDropdowns(element);
        }
        
        // Reinitialize other components as needed
        this.reinitializeTooltips(element);
        this.reinitializeModals(element);
    }

    reinitializeStrategyComponents(element) {
        // Reinitialize strategy-specific components
        const strategyCards = element.querySelectorAll('.strategy-card');
        strategyCards.forEach(card => {
            this.setupStrategyCardEvents(card);
        });
        
        const gridTables = element.querySelectorAll('.grid-table');
        gridTables.forEach(table => {
            this.setupGridTableEvents(table);
        });
    }

    setupRealtimeUpdates(element) {
        // Setup WebSocket subscriptions for new elements
        const realtimeElements = element.querySelectorAll('[data-realtime]');
        realtimeElements.forEach(el => {
            const type = el.dataset.realtime;
            const id = el.dataset.id;
            
            if (window.app && window.app.wsManager) {
                window.app.wsManager.subscribe(type, id);
            }
        });
    }

    validateForm(form) {
        if (window.app && window.app.validateForm) {
            return window.app.validateForm(form);
        }
        return true;
    }

    validateElement(element) {
        if (window.app && window.app.validateField) {
            return window.app.validateField(element);
        }
        return true;
    }

    setupEventListenersInElement(element) {
        // Setup click handlers for buttons
        const buttons = element.querySelectorAll('button[data-action]');
        buttons.forEach(button => {
            button.addEventListener('click', this.handleButtonClick.bind(this));
        });
        
        // Setup form handlers
        const forms = element.querySelectorAll('form');
        forms.forEach(form => {
            form.addEventListener('submit', this.handleFormSubmit.bind(this));
        });
    }

    initializeChartsInElement(element) {
        if (window.app && window.app.initializeChartsInContainer) {
            window.app.initializeChartsInContainer(element);
        }
    }

    setupFormValidationInElement(element) {
        if (window.app && window.app.setupFormValidation) {
            window.app.setupFormValidation(element);
        }
    }

    reinitializeTooltips(element) {
        // Reinitialize tooltips if using a tooltip library
        const tooltips = element.querySelectorAll('[data-tooltip]');
        tooltips.forEach(tooltip => {
            // Initialize tooltip
        });
    }

    reinitializeModals(element) {
        // Reinitialize modals
        const modals = element.querySelectorAll('.modal');
        modals.forEach(modal => {
            if (window.app && window.app.components && window.app.components.modal) {
                window.app.components.modal.initializeModal(modal);
            }
        });
    }

    setupStrategyCardEvents(card) {
        const startBtn = card.querySelector('.start-strategy');
        const pauseBtn = card.querySelector('.pause-strategy');
        const stopBtn = card.querySelector('.stop-strategy');
        const deleteBtn = card.querySelector('.delete-strategy');
        
        if (startBtn) {
            startBtn.addEventListener('click', this.handleStrategyStart.bind(this));
        }
        if (pauseBtn) {
            pauseBtn.addEventListener('click', this.handleStrategyPause.bind(this));
        }
        if (stopBtn) {
            stopBtn.addEventListener('click', this.handleStrategyStop.bind(this));
        }
        if (deleteBtn) {
            deleteBtn.addEventListener('click', this.handleStrategyDelete.bind(this));
        }
    }

    setupGridTableEvents(table) {
        // Setup events for grid table interactions
        const rows = table.querySelectorAll('tbody tr');
        rows.forEach(row => {
            row.addEventListener('click', this.handleGridRowClick.bind(this));
        });
    }

    handleButtonClick(e) {
        const button = e.target;
        const action = button.dataset.action;
        
        // Handle different button actions
        switch (action) {
            case 'confirm':
                return this.handleConfirmAction(button);
            case 'cancel':
                return this.handleCancelAction(button);
            default:
                return true;
        }
    }

    handleFormSubmit(e) {
        const form = e.target;
        
        // Validate form before submission
        if (!this.validateForm(form)) {
            e.preventDefault();
            return false;
        }
        
        return true;
    }

    handleConfirmAction(button) {
        const message = button.dataset.confirmMessage || 'Czy jesteś pewien?';
        return confirm(message);
    }

    handleCancelAction(button) {
        // Handle cancel action
        const modal = button.closest('.modal');
        if (modal && window.hideModal) {
            window.hideModal(modal.id);
        }
        return false;
    }

    handleStrategyStart(e) {
        const card = e.target.closest('.strategy-card');
        const strategyId = card.dataset.strategyId;
        
        if (confirm('Czy chcesz uruchomić tę strategię?')) {
            // HTMX will handle the actual request
            return true;
        }
        
        e.preventDefault();
        return false;
    }

    handleStrategyPause(e) {
        const card = e.target.closest('.strategy-card');
        const strategyId = card.dataset.strategyId;
        
        if (confirm('Czy chcesz wstrzymać tę strategię?')) {
            return true;
        }
        
        e.preventDefault();
        return false;
    }

    handleStrategyStop(e) {
        const card = e.target.closest('.strategy-card');
        const strategyId = card.dataset.strategyId;
        
        if (confirm('Czy chcesz zatrzymać tę strategię? Wszystkie aktywne zlecenia zostaną anulowane.')) {
            return true;
        }
        
        e.preventDefault();
        return false;
    }

    handleStrategyDelete(e) {
        const card = e.target.closest('.strategy-card');
        const strategyId = card.dataset.strategyId;
        
        if (confirm('Czy chcesz usunąć tę strategię? Ta operacja jest nieodwracalna.')) {
            return true;
        }
        
        e.preventDefault();
        return false;
    }

    handleGridRowClick(e) {
        const row = e.target.closest('tr');
        const orderId = row.dataset.orderId;
        
        // Handle grid row click (e.g., show order details)
        if (orderId) {
            this.showOrderDetails(orderId);
        }
    }

    showOrderDetails(orderId) {
        // Show order details modal or navigate to details page
        if (window.showModal) {
            window.showModal('order-details-modal', { orderId });
        }
    }
}

// Initialize HTMX integration when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.htmxIntegration = new HTMXIntegration();
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = HTMXIntegration;
}