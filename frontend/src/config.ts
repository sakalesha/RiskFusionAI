// Centralized configuration for API endpoints
// In Vite, environment variables are exposed on import.meta.env
// We define sensible defaults for local development

const getApiUrl = () => {
    return import.meta.env.VITE_API_URL || 'http://localhost:8000';
};

const getWsUrl = () => {
    // If VITE_WS_URL is explicitly set, use it.
    // Otherwise, we can infer it from the VITE_API_URL if it's set, 
    // or fallback to ws://localhost:8000/ws
    const explicitWs = import.meta.env.VITE_WS_URL;
    if (explicitWs) return explicitWs;

    const apiUrl = import.meta.env.VITE_API_URL;
    if (apiUrl) {
        // e.g. https://api.render.com -> wss://api.render.com/ws
        const wsProtocol = apiUrl.startsWith('https') ? 'wss:' : 'ws:';
        const urlWithoutProtocol = apiUrl.replace(/^https?:\/\//, '');
        return `${wsProtocol}//${urlWithoutProtocol}/ws`;
    }

    return 'ws://localhost:8000/ws';
};

export const API_URL = getApiUrl();
export const WS_URL = getWsUrl();
