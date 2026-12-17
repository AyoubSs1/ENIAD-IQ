FROM nginx:1.28-alpine
WORKDIR /etc/nginx
COPY default.conf /etc/nginx/nginx.conf
USER nginx
EXPOSE 8080
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
