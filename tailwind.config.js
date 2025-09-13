/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html", // arquivos Jinja2/HTML do Flask
    "./static/**/*.js",      // se tiver JS
    "./*.html"               // qualquer HTML solto na raiz
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
