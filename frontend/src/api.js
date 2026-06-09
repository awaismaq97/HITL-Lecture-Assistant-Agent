/**
 * API client for HITL Lecture Assistant backend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Start a new research workflow
 * @param {string} query - The research question
 * @returns {Promise} Response with thread_id, status, draft_plan, claims, logs
 */
export const startResearch = async (query) => {
  try {
    const response = await api.post('/start', { query });
    return response.data;
  } catch (error) {
    console.error('Error starting research:', error);
    throw error;
  }
};

/**
 * Resume a paused workflow with human feedback
 * @param {string} threadId - The workflow thread ID
 * @param {string} action - User's selected action
 * @param {string} feedback - User's custom notes
 * @returns {Promise} Response with status, final_brief, logs
 */
export const resumeResearch = async (threadId, action, feedback) => {
  try {
    const response = await api.post('/resume', {
      thread_id: threadId,
      action,
      feedback,
    });
    return response.data;
  } catch (error) {
    console.error('Error resuming research:', error);
    throw error;
  }
};

/**
 * Get the current status of a workflow
 * @param {string} threadId - The workflow thread ID
 * @returns {Promise} Response with status, current_node, logs, draft_plan, final_brief
 */
export const getStatus = async (threadId) => {
  try {
    const response = await api.get(`/status/${threadId}`);
    return response.data;
  } catch (error) {
    console.error('Error getting status:', error);
    throw error;
  }
};

export default api;
