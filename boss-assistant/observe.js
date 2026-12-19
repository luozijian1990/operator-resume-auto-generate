// Read the page's own responses. Never replay requests or consume the original body.
(() => {
  function isDetail(url) {
    try {
      const target = new URL(url, location.href);
      return target.origin === location.origin && /\/detail\.json$/i.test(target.pathname);
    } catch { return false; }
  }

  function publish(data) {
    const zp = data?.zpData;
    const job = zp?.jobInfo;
    if (!job) return;
    const brand = zp.brandComInfo || {};
    const strings = list => Array.isArray(list) ? list.filter(s => typeof s === 'string') : [];
    window.dispatchEvent(new CustomEvent('boss-assistant-detail', { detail: JSON.stringify({
      id: job.encryptId || job.encryptJobId,
      job_name: job.jobName,
      city: job.locationName || job.cityName,
      district: job.areaDistrict,
      business_district: job.businessDistrict,
      salary: job.salaryDesc,
      experience: job.experienceName || job.jobExperience,
      degree: job.degreeName || job.jobDegree,
      industry: brand.industryName || brand.industry,
      company_name: brand.brandName,
      company_scale: brand.scaleName,
      company_stage: brand.stageName,
      skills: strings(job.showSkills || job.skills),
      welfare: strings(brand.labels),
      description: job.postDescription,
      address: job.address,
      boss_title: zp.bossInfo?.title,
      brand_introduce: brand.introduce,
    }) }));
  }

  const originalFetch = window.fetch;
  window.fetch = async function (...args) {
    const response = await originalFetch.apply(this, args);
    if (response.ok && isDetail(response.url)) readCopy(response);
    return response;
  };

  async function readCopy(response) {
    try { publish(await response.clone().json()); } catch { /* Non-JSON response */ }
  }

  const send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (...args) {
    this.addEventListener('loadend', function () {
      if (this.status !== 200 || !isDetail(this.responseURL)) return;
      try {
        publish(this.responseType === 'json' ? this.response : JSON.parse(this.responseText));
      } catch { /* Non-JSON response */ }
    }, { once: true });
    return send.apply(this, args);
  };
})();
