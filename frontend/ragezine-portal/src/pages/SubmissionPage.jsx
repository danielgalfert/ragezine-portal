import SubmissionForm from "../components/SubmissionForm";

import "../styles/description.css";
import "../styles/form.css";

export default function SubmissionPage() {
  return (
    <div className="portal-page">
      <section className="hero" id="home">
        <div className="hero-panel">
          <div className="hero-copy">
            <h1 className="hero-title" aria-label="RAGE ZINE">
              <span className="hero-wordmark" aria-hidden="true">
                <span className="hero-wordmark-rage">
                  <span className="hero-letter-heavy">R</span>
                  <span className="hero-letter-regular">A</span>
                  <span className="hero-letter-heavy">G</span>
                  <span className="hero-letter-heavy">E</span>
                </span>
                <span className="hero-wordmark-zine">
                  <span className="hero-letter-light">Z</span>
                  <span className="hero-letter-heavy hero-letter-pair">IN</span>
                  <span className="hero-letter-light">E</span>
                </span>
              </span>
            </h1>
            <p className="hero-subtitle">SUBMISSION PORTAL</p>
            <div className="hero-description">
              <div className="hero-description-section">
                <h2>How can our feminist rage change the world?</h2>
                <p>RAGE Zine is an annual global feminist print and digital zine exploring the theme of feminist rage. We feature a range of voices in the zine: from emerging writers to established artists, from all regions and countries around the world.</p>
              </div>
              <div className="hero-description-section">
                <h2>What we’re looking for</h2>
                <p>We are looking for submissions of all kinds of writing, art, projects and everything in between exploring feminist rage or showcasing it. Multidisciplinarity is a core value for us, so we are looking for work covering a range of themes and disciplines, including politics, literature, art, gender, LGBTQIA+ rights, global health, science, education, psychology, sexuality, visual culture and more. The same goes for form, We also publish a range of forms and mediums, including but not limited to articles, poems, photography, painting, interviews, comics, collage, film stills and digital art, with plenty of work that doesn’t fit neatly into any category.</p>
                <p>We’re especially drawn to original pieces that push beyond the obvious scope of the theme. If your work is experimental, bold or playful, we really want to hear from you.</p>
              </div>
              <div className="hero-description-section">
                <h2>How it works</h2>
                <p>We are primarily looking for finalised submissions, but if you have an idea that’s still taking shape, please feel free to send us an email and we’d be happy to provide some guidance. We also reach out to some writers, artists and creators directly for commissioned pieces and interviews.</p>
                <p>Space in our annual print zine is limited – we usually include somewhere between 50 and 60 pieces, and last year received more than 500 submissions – so we sadly can&apos;t include everything we receive. Because our HQ is in Copenhagen, around a quarter of each issue features submissions from Copenhagen and the rest of Denmark, and the other three quarters showcase work from around the world.</p>
                <p>Please note that RAGE Zine is fully not-for-profit and run entirely by volunteers, so we unfortunately aren’t able to pay contributors at the moment. All contributors are welcome to buy the printed zine at a special contributor’s price, and the digital zine is accessible to all on Issuu.</p>
                <p>Zines are sold at a price covering printing costs, with a small contribution to cover the costs of running RAGE Zine. Any profits are donated to a charity chosen by the RAGE Zine collective (previously to emergency aid for Palestinian women through Women for Women International).</p>
              </div>
              <div className="hero-description-section">
                <h2>How to submit</h2>
                <p>All submissions now go through this new submissions portal. We can&apos;t accept work sent by email or social media, so please use the portal by filling the form below to make sure your submissions reach us.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="submit" id="submit">
        <div className="submit-shell">
          <div className="submit-intro">
            <h2>Submit Here</h2>
            <div className="submission-content">
              <div className="guideline-card">
                <p><span className="sub">Language:</span><br />English is preferred, but we occasionally accept submissions in other languages if you are happy for the submission to be accompanied by an English translation. Our team can help with translations in numerous languages.</p>
              </div>
              <div className="guideline-card">
                <p><span className="sub">Format:</span><br />Text: Word, PDF, or a Google Doc link (max. 1500 words)<br />Visual: TIFF at 300 dpi, PNG, or link<br />Video: MP4, MOV, or WebM, or link</p>
              </div>
              <div className="guideline-card">
                <p><span className="sub">Filename:</span><br />Artist-Name_Submission-Title</p>
              </div>
            </div>
          </div>
          <div className="portal-form-wrap"><SubmissionForm /></div>
        </div>
      </section>
    </div>
  );
}

