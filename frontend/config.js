// ======================================
// CENTRALIZED FRONTEND API CONFIGURATION
// ======================================

(function initializeStockFlowConfig(globalScope) {

    // Map known local frontend ports to their corresponding backend API ports
    const LOCAL_API_BY_PORT = {
        "5500": "http://127.0.0.1:8001",
        "5501": "http://127.0.0.1:8002"
    };

    const existingConfig = globalScope.STOCKFLOW_CONFIG || {};

    const configuredUrl =
        typeof existingConfig.API_BASE_URL === "string"
            ? existingConfig.API_BASE_URL.trim().replace(/\/+$/, "")
            : "";

    const activePort = globalScope.location
        ? globalScope.location.port
        : "";

    const resolvedUrl =
        configuredUrl ||
        LOCAL_API_BY_PORT[activePort] ||
        "http://127.0.0.1:8001";

    globalScope.STOCKFLOW_CONFIG = Object.freeze({
        API_BASE_URL: resolvedUrl
    });

})(window);
