import discord
from discord.ext import commands
from datetime import datetime, timezone
import database
import os

LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID"))

active_sessions = {}

def format_duration(seconds):
    hours, remainder = divmod(seconds, 3600)
    mins, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}h {mins}m {secs}s"
    elif mins > 0:
        return f"{mins}m {secs}s"
    else:
        return f"{secs}s"

class VoiceLogger(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def end_session(self, member, reason="left"):
        user_id = member.id
        if user_id not in active_sessions:
            return

        now = datetime.now(timezone.utc)
        session = active_sessions.pop(user_id)
        join_time = session["join_time"]
        duration_seconds = int((now - join_time).total_seconds())
        duration_str = format_duration(duration_seconds)

        database.save_session(
            user_id=user_id,
            username=str(member),
            channel=session["channel"],
            join_time=join_time.isoformat(),
            leave_time=now.isoformat(),
            duration_seconds=duration_seconds
        )

        log_channel = self.bot.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            if reason == "afk":
                msg = f"💤 **{member.display_name}** was moved to AFK after being in **#{session['channel']}** for **{duration_str}**."
            else:
                msg = f"🎙️ **{member.display_name}** was in **#{session['channel']}** for **{duration_str}**."
            await log_channel.send(msg)

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        user_id = member.id
        now = datetime.now(timezone.utc)
        afk_channel = member.guild.afk_channel

        # Joined a VC
        if before.channel is None and after.channel is not None:
            if afk_channel and after.channel.id == afk_channel.id:
                return
            active_sessions[user_id] = {
                "join_time": now,
                "channel": after.channel.name
            }

        # Moved between channels
        elif before.channel is not None and after.channel is not None:
            if afk_channel and after.channel.id == afk_channel.id:
                await self.end_session(member, reason="afk")
            elif before.channel.id != after.channel.id:
                if user_id in active_sessions:
                    active_sessions[user_id]["channel"] = after.channel.name

        # Left VC entirely
        elif before.channel is not None and after.channel is None:
            await self.end_session(member, reason="left")

    @discord.app_commands.command(name="voicelog", description="See your voice session history")
    async def voicelog(self, interaction: discord.Interaction):
        logs = database.get_user_logs(interaction.user.id)
        if not logs:
            await interaction.response.send_message("No voice sessions logged yet!", ephemeral=True)
            return

        embed = discord.Embed(title=f"🎙️ Voice Log for {interaction.user.display_name}", color=0x5865F2)
        for log in logs[-5:]:
            embed.add_field(
                name=f"#{log['channel']} — {log['join_time'][:10]}",
                value=f"Duration: `{format_duration(log['duration_seconds'])}`",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(VoiceLogger(bot))