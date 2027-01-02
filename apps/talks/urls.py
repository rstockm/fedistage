from django.urls import path

from . import avatar
from . import views_actions as actions
from . import views_admin as admin
from . import views_auth as auth
from . import views_events as events
from . import views_public as public
from . import views_speakers as speakers
from . import views_studio as studio

slide = "p/<uuid:talk_id>/v/<int:number>/s/<int:position>/"

urlpatterns = [
    path("", public.home, name="home"),
    path("health/", public.health, name="health"),
    path("veranstaltung/<int:event_id>/", events.event_page, name="event"),
    path("veranstaltung/<int:event_id>/bearbeiten/", events.event_edit, name="event-edit"),
    path("u/<str:acct>/", public.profile, name="profile"),
    path("p/<uuid:talk_id>/", public.player, name="talk"),
    path("p/<uuid:talk_id>/v/<int:number>/", public.player, name="version"),
    path("p/<uuid:talk_id>/zahlen/", public.stats, name="stats"),
    path("p/<uuid:talk_id>/v/<int:number>/folien/", public.slides, name="slides"),
    path(slide, public.player, name="slide"),
    path(slide + "thumb.webp", public.slide_image, {"kind": "thumb"}, name="slide-thumb"),
    path(slide + "image.png", public.slide_image, {"kind": "image"}, name="slide-image"),
    path(slide + "image.webp", public.slide_image, {"kind": "light"}, name="slide-light"),
    path(slide + "image.svg", public.slide_vector, name="slide-vector"),
    path(slide + "card.png", public.slide_image, {"kind": "card"}, name="slide-card"),
    path(slide + "qr.svg", public.slide_qr, {"kind": "svg"}, name="slide-qr"),
    path(slide + "qr.png", public.slide_qr, {"kind": "png"}, name="slide-qr-png"),
    path(slide + "gespraech/", public.conversation, name="conversation"),
    path("login/", auth.login_view, name="login"),
    path("login/code/", auth.profile_code_view, name="profile-code"),
    path("oauth/callback", auth.callback, name="oauth-callback"),
    path("logout/", auth.logout_view, name="logout"),
    path("konto/avatar/", avatar.avatar, name="avatar"),
    path("avatar/", avatar.comment_avatar, name="comment-avatar"),
    path("meine/", studio.mine, name="mine"),
    path("hochladen/", studio.upload, name="upload"),
    path("entwurf/<uuid:version_id>/", studio.draft, name="draft"),
    path("entwurf/<uuid:version_id>/abbrechen/", studio.draft_cancel, name="draft-cancel"),
    path("entwurf/<uuid:version_id>/status/", studio.draft_status, name="draft-status"),
    path("entwurf/<uuid:version_id>/bild/<int:position>.png", studio.draft_image, name="draft-image"),
    path("entwurf/<uuid:version_id>/bild/<int:position>.svg", studio.draft_vector, name="draft-vector"),
    path("p/<uuid:talk_id>/verwalten/", studio.manage, name="manage"),
    path("p/<uuid:talk_id>/loeschen/", admin.delete, name="delete"),
    path("mitvortragend/<uuid:speaker_id>/", speakers.invitation, name="invitation"),
    path(
        "mitvortragend/<uuid:speaker_id>/bild/<int:position>.png",
        speakers.preview_image,
        name="invitation-image",
    ),
    path("verwaltung/", admin.overview, name="administration"),
    path("verwaltung/veranstaltungen/", admin.event_list, name="administration-events"),
    path("verwaltung/veranstaltungen/<int:event_id>/", admin.event_manage, name="administration-event"),
    path("p/<uuid:talk_id>/ankuendigen/", actions.announce, name="announce"),
    path("p/<uuid:talk_id>/ausblenden/", actions.hide, name="hide"),
    path("p/<uuid:talk_id>/reaktion/", actions.react, name="react"),
    path(slide + "als-bild/", actions.post_image, name="post-image"),
    path(slide + "antworten/", actions.reply, name="reply"),
    path(slide + "vorschlagen/", actions.offer, name="offer"),
    path("vorschlag/<int:offer_id>/", actions.decide_offer, name="decide-offer"),
    path("vorschlag/<int:offer_id>/vorschau/", public.video_picture, name="video-picture"),
]
