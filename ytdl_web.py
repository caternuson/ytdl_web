import os
import time
import asyncio
import tornado.web
import tornado.websocket
import tornado.template
import json

OUTDIR = "/home/pi/ytdownloads/"

class ShellWebSocketHandler(tornado.websocket.WebSocketHandler):
    def open(self):
        print("WebSocket opened")

    def on_close(self):
        print("WebSocket closed")

    async def on_message(self, message):
        cmd = json.loads(message)
        URL = cmd.get("url", None)
        OPT = cmd.get("opt", None)
        print("URL =", URL)
        print("OPT =", OPT)
        if URL is not None:
            if OPT == "TXT":
                # save URL to text file
                fname = OUTDIR + time.strftime("%Y%m%d_%H%M%S.txt")
                print("TXT: Saving to", fname)
                await self.write_message("Saving to " + fname)
                with open(fname, "w") as fp:
                    fp.write(URL)
            elif OPT == "AUDIO":
                # request audio extraction, format, etc.
                cmd = 'yt-dlp -x --audio-format mp3 --audio-quality 256K '
                # output path
                cmd += '-P {:s} '.format(OUTDIR)
                # output file naming, etc.
                cmd += '-o "%(title)s.mp3" '
                # finally, the URL
                cmd += '"{:s}"'.format(URL)
                print("AUDIO:", cmd)
                await self.run_shell_command(cmd)
            elif OPT == "PLAYLIST":
                # request audio extraction, format, etc.
                cmd = 'yt-dlp -x --audio-format mp3 --audio-quality 256K '
                # output path
                cmd += '-P {:s} '.format(OUTDIR)
                # output file naming, etc.
                cmd += '-o "%(artist)s/%(album)s/%(track)s.mp3" '
                # meta data
                cmd += '--add-metadata '
                # finally, the URL
                cmd += '"{:s}"'.format(URL)
                print("PLAYLIST:", cmd)
                await self.run_shell_command(cmd)
            elif OPT == "VIDEO":
                # just download with all default options
                cmd = 'yt-dlp '
                # output path
                cmd += '-P {:s} '.format(OUTDIR)
                # finally, the URL
                cmd += '"{:s}"'.format(URL)
                print("VIDEO:", cmd)
                await self.run_shell_command(cmd)
            else:
                print("**ERROR** Unknown option:", OPT)

    async def run_shell_command(self, command):
        # Notify client the command is starting
        await self.write_message(f"--- Running command: {command} ---\n")

        try:
            # Use asyncio.subprocess.create_subprocess_shell for non-blocking process management
            process = await asyncio.subprocess.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                # Set bufsize=0 to disable buffering and get output in real-time
            )

            # Stream stdout to the client line by line
            while True:
                line = await process.stdout.readline()
                if not line:
                    break
                await self.write_message(line.decode().strip() + '\n')

            # Wait for the process to finish and get return code
            await process.wait()
            await self.write_message(f"--- Command finished with return code {process.returncode} ---\n")

        except Exception as e:
            await self.write_message(f"--- Error: {e} ---\n")

    def check_origin(self, origin):
        # Allow cross-origin requests for simplicity in development
        return True

class MainHandler(tornado.web.RequestHandler):
    def get(self):
        self.render("ytdl.html")

def make_app():
    settings = {
      "static_path": os.path.join(os.path.dirname(__file__), ""),
      "template_path": os.path.join(os.path.dirname(__file__), ""),
    }
    print(settings)
    return tornado.web.Application([
        (r"/", MainHandler),
        (r"/websocket", ShellWebSocketHandler),
    ], **settings)

async def main():
    app = make_app()
    app.listen(8888)
    print("Server running on http://localhost:8888")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
