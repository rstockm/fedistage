# One talk, many services, one conversation

**Text trial for the MVP.** The people and the talk are invented. We play through an evening at the hackspace. Everyone already has an account with a Fediverse service. Sam and Lea use different servers. What the services actually support is recorded in the [practical check](../fediverse-praxis.md).

## 1. Lea: “But I'm already signed in.”

Lea chooses **Upload**. Below “With your Fediverse account you can manage talks here” there is a single field. Lea pastes the link to her profile. `@lea@social.example` works too. The button now reads **Continue at social.example**.

Lea is already signed in there in her browser. She confirms access and immediately sees **“Connected as @lea@social.example”** and **“Upload your first talk”**. She has not filled in another profile. Anyone who only wants to read goes straight to the slides.

Lea uploads “Licht über dem Hackspace”. She checks the [private preview](erstes-hochladen.md) and publishes. Now she can copy the address or choose **Announce in the Fediverse**. Only for the latter does FediStage need her consent to post. Lea sees the text and sends the post from her own account. As soon as this main post is connected, the conversation and reaction features appear in the player. Reading and sharing work before that.

## 2. Lea: “Have a look at exactly this slide.”

Slide 17 shows a green arc above the rooftops. Lea wants to show the image. Under **Share this slide** she has two options:

- **Copy link** is open to everyone. The address always leads to “Slide 17 of 20 · Version 1”. The page delivers the whole slide as a link preview. The receiving client decides whether to show it.
- **Post as image** lets Lea publish exactly this slide below her announcement. She sees the image, the description and the link before sending. Afterwards, **Open image post** leads to exactly this post. The other 19 slides remain reachable via their own addresses.

Sam follows Lea and opens the conversation in their own app. The slide image is visible directly on the post. Sam can reply below it without ever having visited FediStage.

## 3. Sam and Lea: “Who replied to whom here?”

Sam asks about the aurora below the image. When opening the slide, Lea sees the question next to the image. She chooses **Reply**, inserts the matching spot of the recording and sends. Sam gets a reply from Lea in their own app. Shortly afterwards, the conversation in the player looks like this:

> **Sam · v1, slide 17** · Was that really visible to the naked eye?
>
> > **Lea · Reply to Sam** · Yes, but much fainter. Have a look from 12:43.
> >
> > > **Sam · Reply to Lea** · Now I see the difference.
>
> > **Jo · Reply to Sam** · It worked from the yard too!

Every reply leads to the original. The indentation and **“Reply to …”** show the connection on the phone too. The reactions provided by the service are shown with each comment. A public question from the player goes to the same image post. If Lea has never posted the slide in question as an image, the player replies to the announcement and inserts the permanent slide link.

**On this slide** shows the associated branches. **Whole talk** also shows general questions. On opening and after sending, the public thread is reloaded. Private messages stay private. In case of an outage, the slides remain readable and the link to the original reachable. An arbitrary post that merely contains the same web address belongs to its own conversation.

## 4. Sam: “I only wanted to give a heart.”

Sam opens the slide link. Below the title it says **“For the talk · Like · Boost”**. Sam taps the heart. The first time, the account field appears right there. Sam confirms the permission for likes with their own service and returns to slide 17. Only the confirmation on the talk sets the like. No management account is created in the process.

With an active permission, one tap is enough to set or take back, without leaving the page. When writing, one send after the text is enough. The connection can be disconnected. If the home service offers no matching action, a link leads to the post. Opening it never counts as a reaction.

The heart stays the same while paging. There are no per-slide counters. Sam can just as well favourite the main post directly in their own app.

## 5. Robin: “This is exactly where she explains it in the video.”

On PeerTube, Robin chooses **Share from current position**. On slide 17, Robin taps **Suggest material**, pastes the link and sees “To Lea · Slide 17 · PeerTube from 12:43”. If needed, Robin confirms their own account. The input is still there after returning. **Send to Lea only** completes the process.

Under **My talks → Requests**, Lea checks the target and chooses **Add link**. The slide shows **Watch from 12:43**. The video only opens on tapping, on PeerTube. For a recording of her own, Lea adds the link herself.

## 6. Jo: “Would you like to show my photos?”

Jo has published photos on Pixelfed. The same path is enough: **Suggest material → paste post link → Send to Lea only**. Anyone offering a post with several photos links the whole post. Jo needs no permission to post via FediStage.

Lea sees sender and target, opens the original and chooses **Add link** or **Decline**. Only the accepted link appears on the talk. Jo can take it back under **My suggestions**, Lea can remove it under **Manage**. The photos stay on Pixelfed.

## A week later

Lea has inserted a slide. Search finds “Polarlicht” on v2/18. Sam's old link opens v1/17 with the matching image, the conversation and the spot in the video. Likes and boosts still belong to the same talk.

**For the first text trial:** Two people play Sam and Lea. Where do they have to look for a server, create a second account, retype a text or find a question again after returning? That is exactly where we simplify. The [acceptance](../../specs/fedistage-mvp/SPEC.md) then requires a real exchange.
