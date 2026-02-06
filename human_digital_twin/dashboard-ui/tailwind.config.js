/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
        './src/components/**/*.{js,ts,jsx,tsx,mdx}',
        './src/app/**/*.{js,ts,jsx,tsx,mdx}',
    ],
    theme: {
        extend: {
            colors: {
                // Neon Dusk Theme
                // Primary: #00D4FF (Cyan/Neon Blue)
                primary: {
                    50: '#e0faff',
                    100: '#bbf4ff',
                    200: '#86ecff',
                    300: '#3fe2ff',
                    400: '#00d4ff', // Main Neon Blue
                    500: '#00b6eb',
                    600: '#0090c2',
                    700: '#00729d',
                    800: '#006085',
                    900: '#024f6e',
                    950: '#00334a',
                },
                // Background: #020024 (Deep Navy/Black)
                dark: {
                    50: '#eaecf9',
                    100: '#dbe0f5',
                    200: '#c0c8ec',
                    300: '#9aa5e0',
                    400: '#757fd1',
                    500: '#585ec0',
                    600: '#4346a0',
                    700: '#373881',
                    800: '#2f3066',
                    900: '#282952',
                    950: '#020024', // Main Background
                },
                // Aliases for compatibility
                cyan: {
                    400: '#00D4FF',
                    500: '#00b6eb',
                },
                slate: {
                    900: '#020024',
                }
            },
            backgroundImage: {
                'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
                'neon-dusk': 'linear-gradient(135deg, #020024 0%, #090979 35%, #00d4ff 100%)',
                'mesh-gradient': 'radial-gradient(at top left, #00d4ff 0%, transparent 50%), radial-gradient(at bottom right, #020024 0%, transparent 50%)',
            },
            animation: {
                'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
                'float': 'float 6s ease-in-out infinite',
                'glow': 'glow 2s ease-in-out infinite alternate',
            },
            keyframes: {
                float: {
                    '0%, 100%': { transform: 'translateY(0)' },
                    '50%': { transform: 'translateY(-10px)' },
                },
                glow: {
                    '0%': { boxShadow: '0 0 5px rgba(0, 212, 255, 0.5)' },
                    '100%': { boxShadow: '0 0 20px rgba(0, 212, 255, 0.8)' },
                },
            },
        },
    },
    plugins: [],
};
