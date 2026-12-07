# 운영 이미지: 빌드한 뒤 next start 로 띄운다 (07). 개발할 때는 PC 에서 `npx next dev` 를 쓴다
FROM node:24-alpine

WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .
# API 주소는 넣지 않는다: 화면을 연 주소(localhost 또는 PC 의 와이파이 IP)의 8000 포트를 쓴다 (lib/api.ts)
RUN npm run build

ENV NODE_ENV=production
EXPOSE 3000
CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0", "--port", "3000"]
