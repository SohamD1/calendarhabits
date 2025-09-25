import axios from 'axios';

const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const eventService = {
  getEvents: async (startDate = null, endDate = null) => {
    const params = {};
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    const response = await api.get('/events', { params });
    return response.data;
  },

  createEvent: async (eventData) => {
    const response = await api.post('/events', eventData);
    return response.data;
  },

  updateEvent: async (eventId, eventData) => {
    const response = await api.put(`/events/${eventId}`, eventData);
    return response.data;
  },

  deleteEvent: async (eventId) => {
    const response = await api.delete(`/events/${eventId}`);
    return response.data;
  },

  exportToICS: async () => {
    const response = await api.get('/events/export/ics', {
      responseType: 'blob',
    });

    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `chronos_events_${new Date().toISOString().split('T')[0]}.ics`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

export const habitService = {
  getHabits: async (includeInactive = false, checkDate = null) => {
    const params = {};
    if (includeInactive) params.include_inactive = includeInactive;
    if (checkDate) params.check_date = checkDate;
    const response = await api.get('/habits', { params });
    return response.data;
  },

  createHabit: async (habitData) => {
    const response = await api.post('/habits', habitData);
    return response.data;
  },

  updateHabit: async (habitId, habitData) => {
    const response = await api.put(`/habits/${habitId}`, habitData);
    return response.data;
  },

  deleteHabit: async (habitId) => {
    const response = await api.delete(`/habits/${habitId}`);
    return response.data;
  },

  markHabitComplete: async (habitId, notes = null, completionDate = null) => {
    const params = {};
    if (completionDate) params.completion_date = completionDate;
    const response = await api.post(`/habits/${habitId}/complete`, { notes }, { params });
    return response.data;
  },

  unmarkHabitComplete: async (habitId, completionDate = null) => {
    const params = {};
    if (completionDate) params.completion_date = completionDate;
    const response = await api.delete(`/habits/${habitId}/complete`, { params });
    return response.data;
  },

  getHabitHistory: async (habitId, startDate = null, endDate = null) => {
    const params = {};
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    const response = await api.get(`/habits/${habitId}/history`, { params });
    return response.data;
  },
};

export const chatService = {
  sendMessage: async (message) => {
    const response = await api.post('/chat', { message });
    return response.data;
  },
};

export default api;