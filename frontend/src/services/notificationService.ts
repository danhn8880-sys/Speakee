import axiosClient from './AxiosClient';

const urlBase64ToUint8Array = (base64String: string): Uint8Array => {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding)
    .replace(/\-/g, '+')
    .replace(/_/g, '/');
  
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
};

export const notificationService = {
  
  async requestPermission(): Promise<NotificationPermission> {
    if (!('Notification' in window)) {
      throw new Error('This browser does not support notifications');
    }
    return await Notification.requestPermission();
  },
  
  async subscribe(): Promise<void> {
    // 1. Request permission
    const permission = await this.requestPermission();
    if (permission !== 'granted') {
      throw new Error('Notification permission denied');
    }
    
    console.log('✅ Permission granted');
    
    // 2. Get existing service worker or register new one
    console.log('Checking for existing service worker...');
    let registration = await navigator.serviceWorker.getRegistration();
    
    if (!registration) {
      console.log('No existing SW, registering service-worker.js...');
      registration = await navigator.serviceWorker.register('/service-worker.js');
      console.log('Service worker registered:', registration.scope);
    } else {
      console.log('Using existing service worker:', registration.scope);
    }
    
    console.log('Waiting for service worker to be ready...');
    await navigator.serviceWorker.ready;
    console.log('✅ Service worker is ready');
    
    // 3. Get VAPID public key from backend (already in raw base64 format)
    const { data } = await axiosClient.get('/notifications/vapid-public-key');
    const publicKey = data.publicKey;
    
    console.log('VAPID public key:', publicKey);
    console.log('Key length:', publicKey.length);
    
    // 4. Subscribe to push
    try {
      const convertedKey = urlBase64ToUint8Array(publicKey);
      console.log('Converted key length:', convertedKey.length);
      console.log('First 10 bytes:', Array.from(convertedKey.slice(0, 10)));
      
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: convertedKey
      });
      
      console.log('✅ Subscription successful!', subscription.endpoint);
      
      // 5. Send subscription to backend
      const p256dh = subscription.getKey('p256dh');
      const auth = subscription.getKey('auth');
      
      await axiosClient.post('/notifications/subscribe', {
        endpoint: subscription.endpoint,
        keys: {
          p256dh: btoa(String.fromCharCode(...new Uint8Array(p256dh!))),
          auth: btoa(String.fromCharCode(...new Uint8Array(auth!)))
        },
        user_agent: navigator.userAgent
      });
      
      console.log('✅ Successfully subscribed to push notifications');
    } catch (error: any) {
      console.error('❌ Subscription failed:', error);
      console.error('Error name:', error.name);
      console.error('Error message:', error.message);
      throw error;
    }
  },
  
  async unsubscribe(): Promise<void> {
    const registration = await navigator.serviceWorker.ready;
    const subscription = await registration.pushManager.getSubscription();
    
    if (subscription) {
      await axiosClient.post('/notifications/unsubscribe', {
        endpoint: subscription.endpoint
      });
      await subscription.unsubscribe();
      console.log('✅ Successfully unsubscribed from push notifications');
    }
  },
  
  async getHistory(limit = 50) {
    const response = await axiosClient.get(`/notifications/history?limit=${limit}`);
    return response.data.data;
  },
  
  async markAsRead(notificationId: number) {
    await axiosClient.put(`/notifications/mark-read/${notificationId}`);
  },
  
  async testNotification(title: string, body: string, type: string = 'test') {
    const response = await axiosClient.post('/notifications/test', {
      title,
      body,
      notification_type: type,
      url: '/'
    });
    return response.data;
  }
};
