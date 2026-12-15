FROM mcr.microsoft.com/playwright:v1.62.1-noble
WORKDIR /check
COPY --chmod=0644 qa/package.json qa/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY --chown=pwuser:pwuser qa/*.cjs ./
USER pwuser
CMD ["node","walk.cjs"]
