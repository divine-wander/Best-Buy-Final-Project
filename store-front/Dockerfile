FROM nginx:alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY *.html /usr/share/nginx/html/
COPY styles.css app.js /usr/share/nginx/html/

EXPOSE 80