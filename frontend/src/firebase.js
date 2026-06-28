import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

const firebaseConfig = {
  apiKey: "AIzaSyBRDOtMapC-CA8Ar5a4YttBNJRewQ-NVJc",
  authDomain: "chatbot-1c2d2.firebaseapp.com",
  projectId: "chatbot-1c2d2",
  storageBucket: "chatbot-1c2d2.firebasestorage.app",
  messagingSenderId: "253483690162",
  appId: "1:253483690162:web:3099b00be6e519e565c1ab"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);