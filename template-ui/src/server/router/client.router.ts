import * as path from "node:path";
import { FastifyInstance, FastifyRequest, FastifyReply } from "fastify";
import authCheckPlugin from "../plugins/auth-check.plugin.js";
import { agentHost } from "../utils/config.js";

const appData = {
  apiUrl: "/api", // UI backend API - frontend calls UI backend which proxies to agent
  refreshableToken: "", // Unused - token comes from USER_DATA.accessToken
};

async function routes(fastify: FastifyInstance) {
  await fastify.register(authCheckPlugin);

  await fastify.register(import("@fastify/static"), {
    root: path.join(process.cwd(), "dist/frontend"),
    prefix: "/dist/frontend",
    decorateReply: false,
  });

  await fastify.register(import("@fastify/url-data"));

  fastify.get("/_health", (request: FastifyRequest, reply: FastifyReply) => {
    fastify.log.info("Health check request" + request.url);
    reply.send("OK");
  });

  fastify.get("/*", (request: FastifyRequest, reply: FastifyReply) => {
    const session = request.session;
    
    // Set dummy user if auth is disabled and session is empty
    if (process.env.AUTH_ENABLED === "false" && !session.user) {
      session.user = {
        email: "developer@redhat.com",
        email_verified: true,
        family_name: "Developer",
        given_name: "Dev",
        name: "Dev Developer",
        preferred_username: "developer",
        sub: "dev-user-123",
      };
      session.token = {
        access_token: "dev-token",
        expires_at: Date.now() + 1000000000,
        id_token: "dev-id-token",
        refresh_token: "dev-refresh-token",
        scope: "openid profile email",
      };
    }
    
    const { user, token } = session;
    console.log(token);

    const userData = {
      ...user,
      accessToken: token?.access_token,
      expiresAt: token?.expires_at,
    };

    reply.type("text/html");
    reply.send(`<!DOCTYPE html>
                    <html lang="en">
                    <head>
                        <meta charset="UTF-8">
                        <meta name="viewport" content="width=device-width, initial-scale=1.0">
                        <title>Template UI</title>
                        <link rel="stylesheet" href="/dist/frontend/template-ui.css">
                    </head>
                    <body>
                        <div id="root"></div>
                        <script>
                        window.USER_DATA = ${JSON.stringify(userData || {})}
                        window.APP_DATA = ${JSON.stringify(appData)}
                        </script>
                        <script src="/dist/frontend/main.umd.js"></script>
                        
                    </body>
                    </html>
                    `);
  });
}

export { routes as clientRoutes };
