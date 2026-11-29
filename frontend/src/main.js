import { createApp } from 'vue';
import App from './App.vue';
import './styles/tokens.css';
import './styles/base.css';
import { applyTheme } from './utils/theme.js';

applyTheme(); // before mount: avoids a flash of the wrong theme

createApp(App).mount('#app');
