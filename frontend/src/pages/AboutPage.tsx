import { useEffect } from 'react';

export default function AboutPage() {
    useEffect(() => {
        document.title = 'Giới thiệu - Speakee';
        return () => { document.title = 'Speakee'; };
    }, []);

    return <div className="p-6 text-gray-900 dark:text-gray-100"><h1>About Us</h1><p>This is the About page.</p></div>;
}
