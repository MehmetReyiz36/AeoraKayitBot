import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta
import asyncio

# ------------------------------
# ENV LOAD
# ------------------------------
load_dotenv(dotenv_path="KAeora.env")

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise RuntimeError("TOKEN eksik!")

GUILD_ID = int(os.getenv("GUILD_ID") or 0)
if not GUILD_ID:
    raise RuntimeError("GUILD_ID eksik!")

# Roller
def get_role(env_name):
    val = os.getenv(env_name)
    return int(val) if val and val.isdigit() else 0

MEKANIN_SAHİBİ = get_role("MEKANIN_SAHİBİ")
YÖNETİCİ = get_role("YÖNETİCİ")
KAYITSIZ = get_role("KAYITSIZ")
ÜYE = get_role("ÜYE")
ERKEK = get_role("ERKEK")
KIZ = get_role("KIZ")
ŞÜPELİ_HESAP = get_role("ŞÜPELİ_HESAP")  # YENİ

# Kanallar
HOSGELDIN_KANALI = int(os.getenv("HOSGELDIN_KANALI", 0))
KAYIT_KANALI = int(os.getenv("KAYIT_KANALI", 0))
ŞÜPELİ_HESAP_KANALI = int(os.getenv("ŞÜPELİ_HESAP_KANALI", 0))  # YENİ
ŞÜPELİ_HESAP_LOG = int(os.getenv("ŞÜPELİ_HESAP_LOG", 0))  # YENİ - LOG KANALI

KAYIT_SES_KANALLARI = [
    int(os.getenv("KAYIT_SES-1", 0)),
    int(os.getenv("KAYIT_SES-2", 0)),
    int(os.getenv("KAYIT_SES-3", 0)),
    int(os.getenv("KAYIT_SES-4", 0)),
    int(os.getenv("KAYIT_SES-5", 0)),
]
KAYIT_SES_KANALLARI = [ch for ch in KAYIT_SES_KANALLARI if ch != 0]
KAYITSIZ_GOREBILECEGI_KANALLAR = [HOSGELDIN_KANALI] + KAYIT_SES_KANALLARI
KAYITSIZ_GOREBILECEGI_KANALLAR = [ch for ch in KAYITSIZ_GOREBILECEGI_KANALLAR if ch != 0]

# ------------------------------
# EMOJI & RENKLER
# ------------------------------
EMOJI = {
    "success": "Success", "error": "Error", "warning": "Warning", "info": "Info",
    "loading": "Loading", "mute": "Muted", "unmute": "Unmuted", "ban": "Banned",
    "unban": "Unbanned", "role": "Role", "voice": "Voice", "chat": "Chat",
    "command": "Command", "trash": "Trash", "pull": "Pull", "dm": "DM"
}

COLOR = {
    "success": 0x57F287, "error": 0xED4245, "warning": 0xFEE75C,
    "info": 0x5865F2, "neutral": 0x2F3136, "loading": 0x7289DA
}

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.voice_states = True
bot = commands.Bot(command_prefix=".", intents=intents, help_command=None)

# ------------------------------
# YENİ GELİŞTİRİLMİŞ ŞÜPHELİ LOG (ETİKETLİ + DAHA GÜZEL)
# ------------------------------
async def supheli_log(uye: discord.Member, sebep: str, yetkili=None):
    if ŞÜPELİ_HESAP_LOG == 0:
        return
    kanal = bot.get_channel(ŞÜPELİ_HESAP_LOG)
    if not kanal:
        return

    hesap_yasi = datetime.now(timezone.utc) - uye.created_at
    gün = hesap_yasi.days
    saat = hesap_yasi.seconds // 3600
    yaş_metni = f"{gün} gün {saat} saat" if gün > 0 else f"{saat} saat"

    içerik = f"**Yeni Şüpheli Hesap Algılandı!**\n{uye.mention} sunucuya katıldı ve **şüpheli olarak işaretlendi**."

    embed = discord.Embed(color=0xED4245, timestamp=datetime.now(timezone.utc))
    embed.add_field(name="Kullanıcı", value=f"`{uye}` (`{uye.id}`)", inline=True)
    embed.add_field(name="Hesap Yaşı", value=yaş_metni, inline=True)
    embed.add_field(name="Sebep", value=sebep, inline=False)
    
    if yetkili:
        embed.add_field(name="Yetkili", value=f"{yetkili.mention}", inline=False)

    embed.set_author(name="AzerbaycanAzetR • Şüpheli Hesap Sistemi", icon_url=bot.user.display_avatar.url if bot.user.display_avatar else None)
    embed.set_thumbnail(url=uye.display_avatar.url or uye.default_avatar.url)

    try:
        await kanal.send(content=içerik, embed=embed)
    except:
        try:
            await kanal.send(content=f"**Yeni Şüpheli Hesap!** {uye.mention}", embed=embed)
        except:
            pass


# ------------------------------
# KONTROLLER
# ------------------------------
def in_kayit_kanali():
    async def predicate(ctx):
        if KAYIT_KANALI == 0 or ctx.channel.id == KAYIT_KANALI:
            return True
        await ctx.send("Bu komut sadece kayıt kanalında kullanılabilir!", delete_after=5)
        return False
    return commands.check(predicate)

def yetkili_mi():
    async def predicate(ctx):
        if ctx.author.id == ctx.guild.owner_id:
            return True
        if MEKANIN_SAHİBİ and any(r.id == MEKANIN_SAHİBİ for r in ctx.author.roles):
            return True
        if YÖNETİCİ and any(r.id == YÖNETİCİ for r in ctx.author.roles):
            return True
        await ctx.send("Bu komutu sadece yetkili kişiler kullanabilir!", delete_after=5)
        return False
    return commands.check(predicate)

# ------------------------------
# KANAL AYARLARI (HATA YOK - DISCORD YENİ SÜRÜM UYUMLU)
# ------------------------------
async def kanal_ayarları():
    await bot.wait_until_ready()
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        return

    kayitsiz_rol = guild.get_role(KAYITSIZ)
    supheli_rol = guild.get_role(ŞÜPELİ_HESAP)

    for channel in guild.channels:
        if channel.type not in (discord.ChannelType.text, discord.ChannelType.voice, discord.ChannelType.stage_voice):
            continue

        try:
            # ŞÜPHELİ HESAP KANALI
            if channel.id == ŞÜPELİ_HESAP_KANALI:
                if supheli_rol:
                    await channel.set_permissions(supheli_rol, view_channel=True, send_messages=False, read_message_history=True, reason="Şüpheli erişim")
                if kayitsiz_rol:
                    await channel.set_permissions(kayitsiz_rol, view_channel=False, reason="Kayıtsızlar şüpheli kanalını görmesin")
                continue

            # ŞÜPHELİ ROLÜ DİĞER KANALLARI GÖRMESİN
            if supheli_rol and channel.id != ŞÜPELİ_HESAP_KANALI:
                current = channel.overwrites_for(supheli_rol)
                if current.view_channel is not False:
                    await channel.set_permissions(supheli_rol, view_channel=False, reason="Şüpheli diğer kanalları görmesin")

            # KAYITSIZ ROLÜ AYARLARI
            if kayitsiz_rol:
                if channel.id in KAYITSIZ_GOREBILECEGI_KANALLAR:
                    current = channel.overwrites_for(kayitsiz_rol)
                    if (current.view_channel is False or current.view_channel is None or
                        current.send_messages is False or current.connect is False):
                        await channel.set_permissions(
                            kayitsiz_rol,
                            view_channel=True,
                            send_messages=True,
                            connect=True,
                            speak=True,
                            reason="Kayıtsız erişim açıldı"
                        )
                else:
                    current = channel.overwrites_for(kayitsiz_rol)
                    if current.view_channel is True or current.view_channel is None:
                        await channel.set_permissions(kayitsiz_rol, view_channel=False, reason="Kayıtsızlardan gizlendi")

        except Exception as e:
            print(f"[HATA] {channel.name} kanalında izin ayarlanamadı: {e}")
            continue

# ------------------------------
# KAYIT SES KANALLARI - SABİT DURUM
# ------------------------------
async def kayit_ses_durum_guncelle():
    await bot.wait_until_ready()
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        return
    for kanal_id in KAYIT_SES_KANALLARI:
        channel = guild.get_channel(kanal_id)
        if channel and isinstance(channel, discord.VoiceChannel):
            try:
                if getattr(channel, "status", None) != "Hoş geldiniz! Kayıt için lütfen bekleyiniz.":
                    await channel.edit(status="Hoş geldiniz! Kayıt için lütfen bekleyiniz.")
            except:
                pass

@bot.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return
    kanal = before.channel or after.channel
    if not kanal or kanal.id not in KAYIT_SES_KANALLARI:
        return
    await asyncio.sleep(1.5)
    try:
        if getattr(kanal, "status", None) != "Hoş geldiniz! Kayıt için lütfen bekleyiniz.":
            await kanal.edit(status="Hoş geldiniz! Kayıt için lütfen bekleyiniz.")
    except:
        pass

# ------------------------------
# ŞÜPELİ HESAP KONTROL (OTOMATİK)
# ------------------------------
async def supheli_kontrol(member: discord.Member):
    if member.bot or member.guild.id != GUILD_ID:
        return

    hesap_yasi = datetime.now(timezone.utc) - member.created_at
    yedi_gun = timedelta(days=7)

    supheli_rol = member.guild.get_role(ŞÜPELİ_HESAP)
    kayitsiz_rol = member.guild.get_role(KAYITSIZ)

    if not supheli_rol or not kayitsiz_rol:
        return

    if hesap_yasi <= yedi_gun:
        if supheli_rol not in member.roles:
            try:
                await member.edit(nick="İsim | Yaş", reason="Yeni hesap - Şüpheli")
                await member.remove_roles(*[r for r in member.roles if r != member.guild.default_role], reason="Şüpheli temizlik")
                await member.add_roles(supheli_rol, reason="Hesap 7 günden küçük")
                # LOG GÖNDER
                await supheli_log(member, "Hesap 7 günden küçük → Otomatik şüpheli")
            except:
                pass
    else:
        if supheli_rol in member.roles:
            try:
                await member.remove_roles(supheli_rol, reason="Hesap 7 günü geçti")
                if kayitsiz_rol not in member.roles:
                    await member.add_roles(kayitsiz_rol, reason="Şüpheli → Kayıtsız")
            except:
                pass

# ------------------------------
# TÜM_YETKİLİLER KONTROL FONKSİYONU
# ------------------------------
def tum_yetkili_kontrol():
    yetkili_rol_ids = [int(rid.strip()) for rid in os.getenv("TÜM_YETKİLİLER", "").split(",") if rid.strip().isdigit()]
    async def predicate(ctx):
        if not any(role.id in yetkili_rol_ids for role in ctx.author.roles):
            await ctx.send("Bu komutu kullanmaya **yetkin yok**!", delete_after=7)
            return False
        return True
    return commands.check(predicate)

# ------------------------------
# YENİ ÜYE GELİNCE
# ------------------------------
@bot.event
async def on_member_join(member):
    if member.bot or member.guild.id != GUILD_ID:
        return

    await supheli_kontrol(member)

    guild = member.guild
    uye_sayisi = guild.member_count

    olusturulma = member.created_at
    su_an = datetime.now(timezone.utc)
    fark = su_an - olusturulma
    yil = fark.days // 365
    kalan_gun = fark.days % 365
    ay = kalan_gun // 30
    gun = kalan_gun % 30
    yas_parcalar = []
    if yil > 0: yas_parcalar.append(f"{yil} YIL")
    if ay > 0: yas_parcalar.append(f"{ay} AY")
    if gun > 0: yas_parcalar.append(f"{gun} GÜN")
    if not yas_parcalar: yas_parcalar.append("0 GÜN")
    yas_metni = " | ".join(yas_parcalar)

    aylar = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    gun_isimleri = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
    tarih_str = f"{olusturulma.day} {aylar[olusturulma.month]} {olusturulma.year} {gun_isimleri[olusturulma.weekday()]} {olusturulma.strftime('%H:%M')}"

    if HOSGELDIN_KANALI:
        kanal = guild.get_channel(HOSGELDIN_KANALI)
        if kanal:
            supheli_rol = guild.get_role(ŞÜPELİ_HESAP)
            if supheli_rol and supheli_rol in member.roles:
                await kanal.send(
                    f"**{member.mention}**Kullanıcısının Hesabı **7 Günden Az** Açıldığı İçin **Şüpheli** Oldu.\n"
                    f"Hesap Açılış: **{yas_metni}** önce ({tarih_str})\n"
                    f"Şüpheli kanalına yönlendirildi. 7 gün sonra doğrulama yapabilir."
                )
            else:
                await kanal.send(
                    f"<@{member.id}>, **AZERBAYCANAZETR** Sunucumuza Hoş Geldin. "
                    f"Seninle birlikte sunucumuz **{uye_sayisi}** üye sayısına ulaştı. "
                    f"Hesabın **{yas_metni}** önce **{tarih_str}** tarihinde oluşturulmuş. "
                    f"**KAYIT SES** Kanalına katılarak \"İsim | Yaş\" vererek kayıt olabilirsiniz. "
                    f"Takviye yaparak bize destek olabilirsiniz. <@&{YÖNETİCİ}> "
                    f"**Kayıt olduktan sonra kuralları okuduğunuzu kabul edeceğiz.**"
                )

    bot.loop.create_task(kanal_ayarları())

@bot.event
async def on_member_update(before, after):
    if before.roles != after.roles:
        await asyncio.sleep(1)
        bot.loop.create_task(kanal_ayarları())

# ------------------------------
# ŞÜPELİ DOĞRULAMA MENÜSÜ
# ------------------------------
class SupheliDogrula(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Doğrulandım",
        style=discord.ButtonStyle.green,
        custom_id="supheli_dogrula_persistent_button"
    )
    async def dogrula(self, interaction: discord.Interaction, button: discord.ui.Button):
        member = interaction.user
        supheli_rol = interaction.guild.get_role(ŞÜPELİ_HESAP)
        kayitsiz_rol = interaction.guild.get_role(KAYITSIZ)

        if not supheli_rol or supheli_rol not in member.roles:
            await interaction.response.send_message("Zaten şüpheli değilsin!", ephemeral=True)
            return

        hesap_yasi = datetime.now(timezone.utc) - member.created_at
        if hesap_yasi <= timedelta(days=7):
            kalan_gun = 7 - hesap_yasi.days
            kalan_saat = int((timedelta(days=7) - hesap_yasi).seconds // 3600)
            await interaction.response.send_message(
                f"Hesabın henüz 7 günü doldurmadı.\n"
                f"**{kalan_gun} gün {kalan_saat} saat** beklemelisin.",
                ephemeral=True
            )
            return

        try:
            await member.remove_roles(supheli_rol, reason="7 gün geçti - doğrulandı")
            await member.add_roles(kayitsiz_rol, reason="Şüpheli → Kayıtsız")
            await interaction.response.send_message(
                "Başarıyla doğrulandın! Artık kayıtsız rolün verildi.",
                ephemeral=True
            )
            bot.loop.create_task(kanal_ayarları())
        except Exception as e:
            await interaction.response.send_message("Bir hata oluştu, yetkiliye bildir.", ephemeral=True)
            print(f"[HATA] Şüpheli doğrulama: {e}")

@bot.command(name="şüpelimenü")
@tum_yetkili_kontrol()
async def supheli_menu(ctx):
    if ctx.channel.id != ŞÜPELİ_HESAP_KANALI:
        await ctx.send("Bu komut **sadece şüpheli hesap kanalında** kullanılabilir!", delete_after=7)
        return

    embed = discord.Embed(
        title="Şüpheli Hesap Doğrulaması",
        description=(
            "**Neden şüpheli oldum?**\n"
            "• Hesabın 7 günden daha yeni açılmış.\n"
            "• Sahte hesap ve spam koruması için bu sistem kullanılıyor.\n\n"
            "**Ne yapmalıyım?**\n"
            "Hesabın **7 günü** doldurduğunda aşağıdaki butona basarak doğrulama yapabilirsin.\n"
            "Doğrulandıktan sonra otomatik olarak **Kayıtsız** rolü alacaksın."
        ),
        color=0xED4245
    )
    embed.set_footer(text="AzerbaycanAzetR • Güvenlik Sistemi")

    try:
        await ctx.send(embed=embed, view=SupheliDogrula())
        await ctx.message.delete()
    except Exception as e:
        await ctx.send(f"Mesaj gönderilemedi: `{e}`", delete_after=10)

@bot.command(name="şüpeli")
@in_kayit_kanali()
@tum_yetkili_kontrol()
async def supheli_yap(ctx, uye: discord.Member):
    if uye.bot:
        return await ctx.send("Botlar şüpheli yapılamaz!")
    if ŞÜPELİ_HESAP == 0:
        return await ctx.send("Şüpheli rol ID'si eksik!")

    rol = ctx.guild.get_role(ŞÜPELİ_HESAP)
    if not rol:
        return await ctx.send("Şüpheli rolü bulunamadı!")

    try:
        await uye.edit(nick="İsim | Yaş", reason="Manuel şüpheli - Yetkili")
        await uye.remove_roles(*[r for r in uye.roles if r != uye.guild.default_role], reason="Şüpheli temizlik")
        await uye.add_roles(rol, reason="Yetkili tarafından şüpheli yapıldı")
        await ctx.send(f"{uye.mention} artık **şüpheli hesap** olarak işaretlendi.")
        await supheli_log(uye, "Manuel olarak şüpheli yapıldı", ctx.author)  # LOG
        bot.loop.create_task(kanal_ayarları())
    except discord.Forbidden:
        await ctx.send("Botun yetkisi yok!")
    except Exception as e:
        await ctx.send(f"Hata: `{e}`")

@bot.command(name="şüpesiz")
@in_kayit_kanali()
@tum_yetkili_kontrol()
async def suphesiz_yap(ctx, uye: discord.Member):
    supheli_rol = ctx.guild.get_role(ŞÜPELİ_HESAP)
    kayitsiz_rol = ctx.guild.get_role(KAYITSIZ)

    if not supheli_rol or not kayitsiz_rol:
        return await ctx.send("Roller eksik! (.env kontrol et)")

    if supheli_rol not in uye.roles:
        return await ctx.send("Bu kullanıcı zaten şüpheli değil.")

    try:
        await uye.remove_roles(supheli_rol, reason="Yetkili tarafından şüphesiz")
        await uye.add_roles(kayitsiz_rol, reason="Şüpheli → Kayıtsız")
        await ctx.send(f"{uye.mention} şüpheli rolü alındı → **Kayıtsız** yapıldı.")
        bot.loop.create_task(kanal_ayarları())
    except discord.Forbidden:
        await ctx.send("Botun yetkisi yok!")
    except Exception as e:
        await ctx.send(f"Hata: `{e}`")

# ------------------------------
# ŞÜPELİ KANALINDA YAZMA ENGELLE
# ------------------------------
@bot.event
async def on_message(message):
    if message.channel.id == ŞÜPELİ_HESAP_KANALI and not message.author.bot:
        if isinstance(message.author, discord.Member):
            supheli_rol = message.guild.get_role(ŞÜPELİ_HESAP)
            if supheli_rol and supheli_rol in message.author.roles:
                try:
                    await message.delete()
                except:
                    pass
                return
    await bot.process_commands(message)

# ------------------------------
# CİNSİYET SEÇİM DROPDOWN
# ------------------------------
class CinsiyetSec(discord.ui.Select):
    def __init__(self, hedef_uye: discord.Member, isim: str, yas: int):
        self.hedef_uye = hedef_uye
        self.isim = isim.strip().title()
        self.yas = yas

        options = [
            discord.SelectOption(label="Erkek Kayıt", value="erkek"),
            discord.SelectOption(label="Kız Kayıt", value="kiz")
        ]
        super().__init__(
            placeholder="Cinsiyet seç...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        secilen = self.values[0]
        cinsiyet = "Erkek" if secilen == "erkek" else "Kız"
        rol_id = ERKEK if secilen == "erkek" else KIZ

        cinsiyet_rol = interaction.guild.get_role(rol_id)
        uye_rol = interaction.guild.get_role(ÜYE)
        kayitsiz_rol = interaction.guild.get_role(KAYITSIZ)

        if not cinsiyet_rol or not uye_rol:
            return await interaction.response.edit_message(content="Roller eksik!", view=None)

        try:
            yeni_isim = f"{self.isim} | {self.yas}"[:32]
            if kayitsiz_rol and kayitsiz_rol in self.hedef_uye.roles:
                await self.hedef_uye.remove_roles(kayitsiz_rol)
            if uye_rol not in self.hedef_uye.roles:
                await self.hedef_uye.add_roles(uye_rol)
            eski = ERKEK if any(r.id == ERKEK for r in self.hedef_uye.roles) else KIZ if any(r.id == KIZ for r in self.hedef_uye.roles) else None
            if eski and eski != rol_id:
                await self.hedef_uye.remove_roles(interaction.guild.get_role(eski))
            await self.hedef_uye.add_roles(cinsiyet_rol)
            await self.hedef_uye.edit(nick=yeni_isim, reason=f"Kayıt: {cinsiyet}")
            await interaction.response.edit_message(
                content=f"{self.hedef_uye.mention} başarıyla **{cinsiyet}** olarak kayıt edildi.",
                view=None
            )
        except discord.Forbidden:
            await interaction.response.edit_message(content="Botun yetkisi yok!", view=None)
        except Exception as e:
            await interaction.response.edit_message(content=f"Hata: {e}", view=None)

class CinsiyetView(discord.ui.View):
    def __init__(self, hedef_uye, isim, yas):
        super().__init__(timeout=300)
        self.add_item(CinsiyetSec(hedef_uye, isim, yas))
    async def on_timeout(self):
        try:
            await self.message.edit(view=None, content="Kayıt zaman aşımına uğradı.")
        except:
            pass

@bot.command(name="k")
@in_kayit_kanali()
@tum_yetkili_kontrol()
async def kayit(ctx: commands.Context, uye: discord.Member, *, isim_ve_yas: str):
    if uye.bot:
        return await ctx.send("Botlar kayıt edilemez!")
    try:
        parts = isim_ve_yas.strip().rsplit(maxsplit=1)
        if len(parts) != 2:
            return await ctx.send("Doğru kullanım: `.k @üye İsim Yaş`")
        isim, yas_str = parts
        yas = int(yas_str)
        if not (1 <= yas <= 99):
            return await ctx.send("Yaş 1-99 arasında olmalı!")
        if len(isim.strip()) < 2:
            return await ctx.send("İsim çok kısa!")
    except ValueError:
        return await ctx.send("Yaş sayı olmalı!")

    view = CinsiyetView(uye, isim, yas)
    msg = await ctx.send(
        f"**Kayıt Bilgileri**\n\n**Üye:** {uye.mention}\n**İsim:** {isim.title()}\n**Yaş:** {yas}",
        view=view
    )
    view.message = msg

@bot.command(name="kayıtsız")
@in_kayit_kanali()
@tum_yetkili_kontrol()
async def kayitsiz_yap(ctx: commands.Context, uye: discord.Member):
    if uye.bot:
        return await ctx.send("Botlar kayıtsız yapılamaz!")
    if KAYITSIZ == 0:
        return await ctx.send("Kayıtsız rolü eksik!")

    rol = ctx.guild.get_role(KAYITSIZ)
    if not rol:
        return await ctx.send("Kayıtsız rolü bulunamadı!")

    try:
        await uye.edit(nick="İsim | Yaş", reason="Kayıt sıfırlandı - Yetkili")
        await uye.remove_roles(*[r for r in uye.roles if r.is_assignable()], reason="Tüm roller alındı")
        await uye.add_roles(rol, reason="Kayıtsız yapıldı")
        await ctx.send(f"{uye.mention} başarıyla **kayıtsız** yapıldı.")
        bot.loop.create_task(kanal_ayarları())
    except discord.Forbidden:
        await ctx.send("Botun yetkisi yok!")
    except Exception as e:
        await ctx.send(f"Hata: `{e}`")

@bot.command(name="teyithelp")
async def help_command(ctx):
    embed = discord.Embed(
        title="Teyit & Şüpheli Hesap Sistemi",
        description="Sunucumuzda kullanılan tüm teyit komutları aşağıdadır.",
        color=0x5865F2
    )
    embed.set_thumbnail(url=bot.user.display_avatar.url)
    embed.set_footer(text=f"{ctx.author.name} tarafından istendi", icon_url=ctx.author.display_avatar.url)

    yetkili = (
        "`.k @üye İsim Yaş` → Kullanıcıyı erkek/kız olarak kayıt eder (dropdown çıkar)\n"
        "`.kayıtsız @üye` → Kullanıcının tüm rollerini alıp kayıtsız yapar\n"
        "`.şüpeli @üye` → Kullanıcının tüm rollerini alıp **Şüpheli Hesap** rolü verir\n"
        "`.şüpesiz @üye` → Şüpheli rolünü alıp yerine **Kayıtsız** rolü verir\n"
        "`.şüpelimenü` → Şüpheli kanalına doğrulama menüsünü atar"
    )
    embed.add_field(name="Yetkili Komutları", value=yetkili, inline=False)

    genel = (
        "`.teyithelp` → Bu yardım mesajını gösterir\n\n"
        "**Otomatik Sistemler:**\n"
        "• Hesap 7 günden küçükse → otomatik **Şüpheli Hesap** rolü alır\n"
        "• Şüpheli kanalında kimse yazamaz (otomatik silinir)\n"
        "• Hesap 7 günü doldurunca şüpheli kanalındaki **Doğrulandım** butonuna basarak kayıtsız olabilir"
    )
    embed.add_field(name="Genel Bilgiler", value=genel, inline=False)

    await ctx.send(embed=embed)



@bot.event
async def on_ready():
    print(f"Bot aktif → {bot.user}")
    print("Tüm sistemler çalışıyor → Kayıt + Şüpheli Sistemi Hazır!")
    
    bot.add_view(SupheliDogrula())
    
    bot.loop.create_task(kanal_ayarları())
    bot.loop.create_task(kayit_ses_durum_guncelle())

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return

if __name__ == "__main__":
    bot.run(TOKEN)